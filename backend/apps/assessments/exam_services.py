"""Timed CBT lifecycle. The server owns the clock, the question set and the score."""
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from apps.question_bank.models import QuestionOption
from apps.subscriptions import access
from shared.exceptions import ApiError

from .models import ExamAnswer, ExamResult, ExamSession, ExamSessionQuestion

IN_PROGRESS, SUBMITTED = ExamSession.Status.IN_PROGRESS, ExamSession.Status.SUBMITTED


def _locked(session_id, user) -> ExamSession:
    # Ownership is part of the lookup: other users' sessions look like missing ones.
    session = ExamSession.objects.select_for_update().filter(pk=session_id, user=user).first()
    if session is None:
        raise Http404
    return session


def _is_due(session, now=None) -> bool:
    return (now or timezone.now()) >= session.expires_at


def _score_and_close(session: ExamSession, *, auto: bool) -> ExamResult:
    items = list(session.items.select_related("answer__selected_option"))
    correct = 0
    for it in items:
        ans = getattr(it, "answer", None)
        if ans is not None and ans.selected_option.is_correct:
            correct += 1
    total = len(items)
    pct = (Decimal(correct) * 100 / Decimal(total)).quantize(Decimal("0.01"), ROUND_HALF_UP) if total else Decimal("0.00")
    result, _ = ExamResult.objects.get_or_create(
        session=session, defaults={"score": correct, "total": total, "percentage": pct, "auto_submitted": auto}
    )
    session.status = SUBMITTED
    session.submitted_at = min(timezone.now(), session.expires_at) if auto else timezone.now()
    session.save(update_fields=["status", "submitted_at"])
    return result


@transaction.atomic
def load(session_id, user) -> ExamSession:
    """Fetch an owned session, auto-submitting it first if its server deadline has passed."""
    session = _locked(session_id, user)
    if session.status == IN_PROGRESS and _is_due(session):
        _score_and_close(session, auto=True)
    return session


@transaction.atomic
def start_exam(user, *, examination, subject, topic=None, year=None, count=20):
    count = min(count, settings.EXAMORA_EXAM_MAX_QUESTIONS)
    now = timezone.now()
    # Duplicate/double-tap start: reuse the live session instead of spending allowance twice.
    for existing in ExamSession.objects.select_for_update().filter(
        user=user, examination=examination, subject=subject, status=IN_PROGRESS
    ):
        if _is_due(existing, now):
            _score_and_close(existing, auto=True)
        else:
            return existing, False
    questions = access.select_for_practice(
        user, examination=examination, subject=subject, topic=topic, year=year, count=count
    )
    duration = len(questions) * settings.EXAMORA_EXAM_SECONDS_PER_QUESTION
    session = ExamSession.objects.create(
        user=user, examination=examination, subject=subject, duration_seconds=duration,
        started_at=now, expires_at=now + timedelta(seconds=duration),
    )
    ExamSessionQuestion.objects.bulk_create(
        ExamSessionQuestion(session=session, question=q, position=i + 1, question_revision=q.revision)
        for i, q in enumerate(questions)
    )
    return session, True


def _require_open(session):
    if session.status != IN_PROGRESS:
        raise ApiError("EXAM_NOT_IN_PROGRESS", "This exam has already been submitted.", 409)
    if _is_due(session):
        raise ApiError("EXAM_EXPIRED", "Time is up. Your exam will be submitted with the answers saved so far.", 409)


@transaction.atomic
def save_answer(session_id, user, *, question_id, option_id, seq):
    session = _locked(session_id, user)
    _require_open(session)
    item = session.items.filter(question_id=question_id).first()
    if item is None:
        raise ApiError("QUESTION_NOT_IN_SESSION", "That question is not part of this exam.", 404)
    option = QuestionOption.objects.filter(pk=option_id, question_id=question_id).first()
    if option is None:
        raise ApiError("INVALID_OPTION", "That option does not belong to this question.", 422)
    current = ExamAnswer.objects.filter(item=item).first()
    if current is None:
        current = ExamAnswer.objects.create(item=item, selected_option=option, seq=seq)
        return current, "saved"
    if seq <= current.seq:  # duplicate or out-of-order retry: keep server state, never regress
        return current, "stale"
    current.selected_option, current.seq = option, seq
    current.save(update_fields=["selected_option", "seq", "updated_at"])
    return current, "saved"


@transaction.atomic
def set_flag(session_id, user, *, question_id, flagged):
    session = _locked(session_id, user)
    _require_open(session)
    updated = session.items.filter(question_id=question_id).update(flagged=flagged)
    if not updated:
        raise ApiError("QUESTION_NOT_IN_SESSION", "That question is not part of this exam.", 404)


@transaction.atomic
def submit(session_id, user) -> ExamResult:
    """Idempotent: repeated submits return the single stored result."""
    session = _locked(session_id, user)
    if session.status == SUBMITTED:
        return session.result
    return _score_and_close(session, auto=_is_due(session))


def review_payload(session: ExamSession) -> list[dict]:
    """Only callable for submitted sessions (view enforces). Reveals key + explanation."""
    items = session.items.select_related("question").prefetch_related("question__options", "answer")
    out = []
    for it in items:
        options = list(it.question.options.all())
        correct = next(o for o in options if o.is_correct)
        ans = getattr(it, "answer", None)
        status = "unanswered" if ans is None else ("correct" if ans.selected_option_id == correct.id else "wrong")
        out.append({
            "position": it.position,
            "question_id": str(it.question_id),
            "status": status,
            "flagged": it.flagged,
            "selected_option_id": str(ans.selected_option_id) if ans else None,
            "correct_option_id": str(correct.id),
            "correct_option_key": correct.key,
            "explanation": it.question.explanation,
            "option_explanations": {o.key: o.why_wrong for o in options if o.why_wrong},
        })
    return out




def close_expired(limit: int = 500) -> int:
    """Sweeper: close exams whose deadline passed without anyone opening them. Safe to run repeatedly."""
    now = timezone.now()
    ids = list(
        ExamSession.objects.filter(status=IN_PROGRESS, expires_at__lte=now).values_list("pk", flat=True)[:limit]
    )
    closed = 0
    for pk in ids:
        with transaction.atomic():
            session = ExamSession.objects.select_for_update().get(pk=pk)
            if session.status == IN_PROGRESS and _is_due(session):
                _score_and_close(session, auto=True)
                closed += 1
    return closed

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.question_bank.models import Question, QuestionOption
from apps.subscriptions import access
from shared.exceptions import ApiError

from .models import PracticeAnswer, PracticeSession, PracticeSessionQuestion


@transaction.atomic
def start_practice(user, *, examination, subject, topic=None, year=None, count=10) -> PracticeSession:
    questions = access.select_for_practice(
        user, examination=examination, subject=subject, topic=topic, year=year, count=count
    )
    session = PracticeSession.objects.create(user=user, examination=examination, subject=subject)
    PracticeSessionQuestion.objects.bulk_create(
        PracticeSessionQuestion(session=session, question=q, position=i + 1, question_revision=q.revision)
        for i, q in enumerate(questions)
    )
    return session


def feedback_for(answer: PracticeAnswer) -> dict:
    """Post-answer feedback (the only place the key and explanation are revealed in practice)."""
    question = answer.item.question
    options = list(question.options.all())
    correct = next(o for o in options if o.is_correct)
    return {
        "question_id": str(question.id),
        "selected_option_id": str(answer.selected_option_id),
        "is_correct": answer.is_correct,
        "correct_option_id": str(correct.id),
        "correct_option_key": correct.key,
        "explanation": question.explanation,
        "option_explanations": {o.key: o.why_wrong for o in options if o.why_wrong},
    }


def submit_answer(session: PracticeSession, *, question_id, option_id) -> tuple[PracticeAnswer, bool]:
    """Returns (answer, created). Idempotent for a repeated identical answer; conflicting re-answer -> 409."""
    try:
        with transaction.atomic():
            item = (
                PracticeSessionQuestion.objects.select_for_update()
                .select_related("question")
                .filter(session=session, question_id=question_id)
                .first()
            )
            if item is None:
                raise ApiError("QUESTION_NOT_IN_SESSION", "That question is not part of this session.", 404)
            existing = PracticeAnswer.objects.filter(item=item).select_related("item__question").first()
            if existing:
                if str(existing.selected_option_id) == str(option_id):
                    return existing, False
                raise ApiError("ALREADY_ANSWERED", "This question has already been answered.", 409)
            q = item.question
            if q.status != Question.Status.PUBLISHED or q.revision != item.question_revision:
                raise ApiError("QUESTION_CHANGED", "This question was corrected or withdrawn. Start a new session.", 409)
            option = QuestionOption.objects.filter(pk=option_id, question=q).first()
            if option is None:
                raise ApiError("INVALID_OPTION", "That option does not belong to this question.", 422)
            answer = PracticeAnswer.objects.create(item=item, selected_option=option, is_correct=option.is_correct)
            if not PracticeSessionQuestion.objects.filter(session=session, answer__isnull=True).exists():
                PracticeSession.objects.filter(pk=session.pk).update(
                    status=PracticeSession.Status.COMPLETED, completed_at=timezone.now()
                )
            return answer, True
    except IntegrityError:
        # Lost a race with an identical concurrent request: return the stored answer.
        existing = PracticeAnswer.objects.select_related("item__question").get(
            item__session=session, item__question_id=question_id
        )
        if str(existing.selected_option_id) == str(option_id):
            return existing, False
        raise ApiError("ALREADY_ANSWERED", "This question has already been answered.", 409) from None

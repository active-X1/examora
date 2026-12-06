"""Backend-enforced access decisions (free years, limited allowance, Pro entitlement).

Fail closed: no rule, no latest_year, or no entitlement => Pro-only.
"""
import random
from collections import Counter, defaultdict

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.question_bank.models import Question, QuestionSource
from shared.exceptions import ApiError

from .models import AccessRule, Entitlement, UsageRecord

PUBLISHABLE = QuestionSource.PUBLISHABLE_RIGHTS
Tier = AccessRule.Tier


def has_active_entitlement(user, examination, now=None) -> bool:
    if settings.EXAMORA_ALL_FREE:  # everything is free for now: treat every user as Pro
        return True
    now = now or timezone.now()
    return Entitlement.objects.filter(
        user=user, examination=examination, status=Entitlement.Status.ACTIVE, starts_at__lte=now, expires_at__gt=now
    ).exists()


def rule_for_year(examination, year):
    """Return the matching AccessRule or None (=> Pro only)."""
    if examination.latest_year is None:
        return None
    back = examination.latest_year - year
    if back < 0:
        return None
    for rule in AccessRule.objects.filter(examination=examination, enabled=True).order_by("years_back_min"):
        if rule.years_back_min <= back and (rule.years_back_max is None or back <= rule.years_back_max):
            return rule
    return None


def _used_counts(user, subject_id):
    return Counter(
        UsageRecord.objects.filter(user=user, subject_id=subject_id).values_list("year", flat=True)
    )


def _lock_user(user):
    # Serialises concurrent allowance consumption for one user (no-op on SQLite, real lock on PostgreSQL).
    return get_user_model().objects.select_for_update().get(pk=user.pk)


@transaction.atomic
def authorize_question(user, question) -> None:
    """Gate for single-question reads. Consumes allowance on first access of a limited-year question."""
    exam = question.examination
    if has_active_entitlement(user, exam):
        return
    rule = rule_for_year(exam, question.year)
    if rule is None or rule.tier == Tier.PRO:
        raise ApiError("PRO_REQUIRED", "This question is available with Pro.", 403)
    if rule.tier == Tier.FREE:
        return
    _lock_user(user)
    if UsageRecord.objects.filter(user=user, question=question).exists():
        return
    used = UsageRecord.objects.filter(user=user, subject=question.subject, year=question.year).count()
    if used >= rule.free_question_limit:
        raise ApiError("ALLOWANCE_EXHAUSTED", "Your free allowance for this subject and year is used up.", 403)
    UsageRecord.objects.create(user=user, question=question, subject=question.subject, year=question.year)


@transaction.atomic
def select_for_practice(user, *, examination, subject, topic=None, year=None, count=10) -> list[Question]:
    """Pick up to `count` random questions the user may access, consuming limited allowance atomically."""
    qs = Question.objects.filter(
        examination=examination, subject=subject, status=Question.Status.PUBLISHED,
        source__rights_status__in=[r.value for r in PUBLISHABLE],
    )
    if topic is not None:
        qs = qs.filter(topic=topic)
    if year is not None:
        qs = qs.filter(year=year)
    rows = list(qs.values_list("id", "year"))
    if not rows:
        raise ApiError("NO_QUESTIONS", "No published questions match your selection.", 404)

    _lock_user(user)
    pro = has_active_entitlement(user, examination)
    rules = {y: rule_for_year(examination, y) for y in {y for _, y in rows}}
    used_counts = _used_counts(user, subject.id)
    already_used = set(
        UsageRecord.objects.filter(user=user, question_id__in=[i for i, _ in rows]).values_list("question_id", flat=True)
    )
    remaining = {
        y: max((r.free_question_limit or 0) - used_counts.get(y, 0), 0)
        for y, r in rules.items() if r and r.tier == Tier.LIMITED
    }

    random.shuffle(rows)
    chosen, new_usage = [], defaultdict(list)
    for qid, y in rows:
        if len(chosen) >= count:
            break
        rule = rules[y]
        if pro or (rule and rule.tier == Tier.FREE):
            chosen.append(qid)
        elif rule and rule.tier == Tier.LIMITED:
            if qid in already_used:
                chosen.append(qid)
            elif remaining[y] > 0:
                remaining[y] -= 1
                new_usage[y].append(qid)
                chosen.append(qid)
    if not chosen:
        if any(r and r.tier == Tier.LIMITED for r in rules.values()):
            raise ApiError("ALLOWANCE_EXHAUSTED", "Your free allowance for this selection is used up.", 403)
        raise ApiError("PRO_REQUIRED", "These questions are available with Pro.", 403)

    UsageRecord.objects.bulk_create(
        [
            UsageRecord(user=user, question_id=qid, subject=subject, year=y)
            for y, ids in new_usage.items() for qid in ids
        ],
        ignore_conflicts=True,
    )
    by_id = {q.id: q for q in Question.objects.filter(id__in=chosen)}
    return [by_id[i] for i in chosen]

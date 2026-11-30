"""Test helpers (factories). Used only by test modules."""
from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.utils import timezone

from apps.examinations.models import Examination, ExaminationSeason, ExaminationSubject, Subject
from apps.question_bank.models import Question, QuestionOption, QuestionReview, QuestionSource
from apps.subscriptions.models import AccessRule, Entitlement

User = get_user_model()
PASSWORD = "S3cure-test-pass!"


def blocks(text):
    return [{"type": "paragraph", "text": text}]


def make_user(email="student@example.com", staff_perms=None):
    user = User.objects.create_user(email=email, password=PASSWORD, is_staff=staff_perms is not None)
    if staff_perms:
        user.user_permissions.set(Permission.objects.filter(codename__in=staff_perms))
    return user


def make_world(latest_year=2026, limit=2):
    """Exam JAMB (latest_year), subject MTH, policy: 0-1 years back free, 2 limited(limit), 3+ pro."""
    exam = Examination.objects.create(code="JAMB", name="JAMB UTME", latest_year=latest_year)
    subject = Subject.objects.create(code="MTH", name="Mathematics")
    ExaminationSubject.objects.create(examination=exam, subject=subject)
    season = ExaminationSeason.objects.create(
        examination=exam, code="S1", name="Season 1",
        starts_at=timezone.now() - timedelta(days=30), ends_at=timezone.now() + timedelta(days=300),
    )
    AccessRule.objects.create(examination=exam, years_back_min=0, years_back_max=1, tier="free")
    AccessRule.objects.create(examination=exam, years_back_min=2, years_back_max=2, tier="limited", free_question_limit=limit)
    AccessRule.objects.create(examination=exam, years_back_min=3, years_back_max=None, tier="pro")
    source = QuestionSource.objects.create(title="Original test content", rights_status="original")
    author = make_user("author@example.com", ["add_question", "change_question", "view_question"])
    reviewer = make_user("reviewer@example.com", ["view_question", "review_question", "publish_question"])
    return SimpleNamespace(exam=exam, subject=subject, season=season, source=source, author=author, reviewer=reviewer)


def make_question(world, year=2026, status="published", correct="B", rights=None):
    source = world.source
    if rights:
        source = QuestionSource.objects.create(title=f"src-{rights}", rights_status=rights)
    q = Question.objects.create(
        examination=world.exam, subject=world.subject, year=year, stem=blocks(f"Question {year}"),
        explanation=blocks("Because."), source=source, status=status, created_by=world.author,
    )
    for i, key in enumerate("ABCD"):
        QuestionOption.objects.create(
            question=q, key=key, content=blocks(f"Option {key}"), is_correct=key == correct, display_order=i + 1,
            why_wrong=None if key == correct else blocks(f"{key} is wrong"),
        )
    if status in ("approved", "published"):
        QuestionReview.objects.create(
            question=q, reviewer=world.reviewer, revision=q.revision, decision="approved",
            answer_key_verified=True, explanation_reviewed=True,
        )
    return q


def grant_pro(user, world, starts=None, expires=None):
    now = timezone.now()
    return Entitlement.objects.create(
        user=user, examination=world.exam, season=world.season,
        starts_at=starts or now - timedelta(days=1), expires_at=expires or now + timedelta(days=30),
    )


def admin_payload(world, year=2026, correct="B"):
    return {
        "examination": "JAMB", "subject": "MTH", "year": year, "difficulty": "easy",
        "stem": blocks("What is 2 + 2?"), "explanation": blocks("Two plus two is four."),
        "source": world.source.pk,
        "options": [
            {"key": k, "content": blocks(v), "is_correct": k == correct, "display_order": i + 1}
            for i, (k, v) in enumerate([("A", "3"), ("B", "4"), ("C", "5"), ("D", "6")])
        ],
    }

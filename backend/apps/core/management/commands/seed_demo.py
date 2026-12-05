"""Create clearly-labelled DEMO data for local development.

Everything here is ORIGINAL placeholder content written for EXAMORA development. It is not JAMB content,
not an official past question, and must never be shipped to real students.
"""
import os
from datetime import UTC, datetime

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.examinations.models import Examination, ExaminationSeason, ExaminationSubject, Subject
from apps.question_bank.models import (
    EditorialAudit,
    Question,
    QuestionOption,
    QuestionReview,
    QuestionSource,
    Topic,
)
from apps.subscriptions.models import AccessRule

P = lambda text: [{"type": "paragraph", "text": text}]  # noqa: E731

DEMO = [  # (year, stem, options A-D, correct index, explanation)
    (2026, "DEMO: What is 7 + 5?", ["10", "11", "12", "13"], 2, "Adding 7 and 5 gives 12."),
    (2026, "DEMO: What is 9 - 4?", ["3", "4", "5", "6"], 2, "Subtracting 4 from 9 gives 5."),
    (2025, "DEMO: What is 6 x 3?", ["12", "15", "18", "21"], 2, "Six groups of three make 18."),
    (2024, "DEMO: What is 20 / 4?", ["4", "5", "6", "8"], 1, "Twenty divided by four is 5."),
    (2024, "DEMO: What is 3 squared?", ["6", "9", "12", "27"], 1, "3 squared is 3 x 3 = 9."),
    (2022, "DEMO: What is 15 + 15?", ["25", "30", "35", "40"], 1, "Fifteen plus fifteen is 30."),
]


class Command(BaseCommand):
    help = "Seed DEMO data (original placeholder content) for local development."

    @transaction.atomic
    def handle(self, *args, **options):
        # The old default password was written in a public repo: only allow it when DEBUG is on.
        password = os.getenv("SEED_STAFF_PASSWORD") or ("demo-pass-change-me" if settings.DEBUG else None)
        if password is None:
            raise CommandError("Set SEED_STAFF_PASSWORD to choose the staff password. Never seed demo staff on a public server.")
        User = get_user_model()
        exam, _ = Examination.objects.update_or_create(code="JAMB", defaults={"name": "JAMB UTME", "latest_year": 2026})
        subject, _ = Subject.objects.get_or_create(code="DEMO-MTH", defaults={"name": "Demo Mathematics"})
        ExaminationSubject.objects.get_or_create(examination=exam, subject=subject)
        ExaminationSeason.objects.get_or_create(
            examination=exam, code="2026",
            defaults={"name": "2026 season (demo dates)", "starts_at": datetime(2026, 1, 1, tzinfo=UTC),
                      "ends_at": datetime(2026, 12, 31, tzinfo=UTC), "status": "active"},
        )
        # Proposed policy from the product brief (UNCONFIRMED): latest two years free, third year 20/subject, older Pro.
        AccessRule.objects.get_or_create(examination=exam, years_back_min=0, years_back_max=1, tier="free")
        AccessRule.objects.get_or_create(examination=exam, years_back_min=2, years_back_max=2, tier="limited",
                                         defaults={"free_question_limit": 20})
        AccessRule.objects.get_or_create(examination=exam, years_back_min=3, years_back_max=None, tier="pro")

        author, _ = User.objects.get_or_create(email="author@examora.local", defaults={"is_staff": True})
        reviewer, _ = User.objects.get_or_create(email="reviewer@examora.local", defaults={"is_staff": True})
        for u in (author, reviewer):
            u.set_password(password)
            u.save()
        from django.contrib.auth.models import Permission
        author.user_permissions.set(Permission.objects.filter(codename__in=[
            "add_question", "change_question", "view_question"]))
        reviewer.user_permissions.set(Permission.objects.filter(codename__in=[
            "view_question", "review_question", "publish_question"]))

        topic, _ = Topic.objects.get_or_create(subject=subject, slug="arithmetic", defaults={"name": "Arithmetic"})
        source, _ = QuestionSource.objects.get_or_create(
            title="EXAMORA demo content", defaults={"organization": "EXAMORA", "rights_status": "original",
                                                    "licence_evidence": "Written for development; not for production."})
        if Question.objects.filter(source=source).exists():
            self.stdout.write("Demo questions already exist; skipping.")
            return
        for year, stem, opts, correct, expl in DEMO:
            q = Question.objects.create(examination=exam, subject=subject, topic=topic, year=year, stem=P(stem),
                                        explanation=P(expl), source=source, status="published", created_by=author)
            QuestionOption.objects.bulk_create(
                QuestionOption(question=q, key="ABCD"[i], content=P(o), is_correct=i == correct, display_order=i + 1)
                for i, o in enumerate(opts))
            QuestionReview.objects.create(question=q, reviewer=reviewer, revision=1, decision="approved",
                                          answer_key_verified=True, explanation_reviewed=True, notes="Demo seed")
            EditorialAudit.objects.create(actor=reviewer, action="published", question=q, revision=1,
                                          detail={"seeded": True})
        self.stdout.write(self.style.SUCCESS(
            "Seeded DEMO data. Staff logins: author@examora.local / reviewer@examora.local (password from SEED_STAFF_PASSWORD or the DEBUG default)."))

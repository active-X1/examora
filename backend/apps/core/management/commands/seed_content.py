"""Load EXAMORA's original practice subjects and questions. Safe to run on every deploy (idempotent).

Unlike seed_demo it creates NO staff accounts and no known passwords, so it is safe on a public server.
"""
import json
from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.core.content.original_questions import SUBJECTS
from apps.examinations.models import Examination, ExaminationSeason, ExaminationSubject, Subject
from apps.question_bank.models import EditorialAudit, Question, QuestionOption, QuestionSource, Topic
from apps.subscriptions.models import AccessRule

SOURCE_TITLE = "EXAMORA original practice questions"
AUTHOR_EMAIL = "content@examora.local"


def blocks(text):
    return [{"type": "paragraph", "text": text}]


def spread(options, correct, i):
    """Rotate the options so correct answers are spread evenly over A-D instead of clustering on one letter."""
    shift = ((i % 4) - correct) % 4
    return [options[(j - shift) % 4] for j in range(4)], i % 4


class Command(BaseCommand):
    help = "Seed the original practice subjects and questions (idempotent, no accounts with passwords)."

    @transaction.atomic
    def handle(self, *args, **options):
        exam, _ = Examination.objects.get_or_create(code="JAMB", defaults={"name": "JAMB UTME", "latest_year": 2026})
        if exam.latest_year is None:
            exam.latest_year = 2026
            exam.save(update_fields=["latest_year"])
        ExaminationSeason.objects.get_or_create(
            examination=exam, code="2026",
            defaults={"name": "2026 season", "starts_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
                      "ends_at": datetime(2026, 12, 31, tzinfo=timezone.utc), "status": "active"},
        )
        # Proposed policy from the product brief (UNCONFIRMED): latest two years free, third year limited, older Pro.
        AccessRule.objects.get_or_create(examination=exam, years_back_min=0, years_back_max=1, tier="free")
        AccessRule.objects.get_or_create(examination=exam, years_back_min=2, years_back_max=2, tier="limited",
                                         defaults={"free_question_limit": 20})
        AccessRule.objects.get_or_create(examination=exam, years_back_min=3, years_back_max=None, tier="pro")

        author, created = get_user_model().objects.get_or_create(email=AUTHOR_EMAIL, defaults={"is_active": False})
        if created:
            author.set_unusable_password()
            author.save()
        source, _ = QuestionSource.objects.get_or_create(
            title=SOURCE_TITLE,
            defaults={"organization": "EXAMORA", "rights_status": "original",
                      "licence_evidence": "Written for EXAMORA with AI assistance. Human proof-reading is still pending."},
        )

        added = 0
        for code, (name, rows) in SUBJECTS.items():
            subject, _ = Subject.objects.get_or_create(code=code, defaults={"name": name})
            ExaminationSubject.objects.get_or_create(examination=exam, subject=subject)
            have = {json.dumps(s, sort_keys=True) for s in
                    Question.objects.filter(source=source, subject=subject).values_list("stem", flat=True)}
            for i, (topic_name, difficulty, stem, options, correct, explanation) in enumerate(rows):
                if json.dumps(blocks(stem), sort_keys=True) in have:
                    continue
                options, correct = spread(options, correct, i)
                topic, _ = Topic.objects.get_or_create(
                    subject=subject, slug=slugify(topic_name), defaults={"name": topic_name})
                q = Question.objects.create(
                    examination=exam, subject=subject, topic=topic, year=2026 if i % 2 == 0 else 2025,
                    difficulty=difficulty, stem=blocks(stem), explanation=blocks(explanation),
                    source=source, status="published", created_by=author)
                QuestionOption.objects.bulk_create(
                    QuestionOption(question=q, key="ABCD"[k], content=blocks(text), is_correct=k == correct,
                                   display_order=k + 1)
                    for k, text in enumerate(options))
                EditorialAudit.objects.create(
                    actor=None, action="seeded", question=q, revision=1,
                    detail={"origin": "seed_content", "note": "AI-drafted original item; human verification pending"})
                added += 1
        self.stdout.write(self.style.SUCCESS(f"seed_content: added {added} questions."))

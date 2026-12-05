from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from apps.core.content.original_questions import SUBJECTS
from apps.examinations.models import Subject
from apps.question_bank.models import Question


class ContentDataTests(TestCase):
    def test_every_row_is_well_formed(self):
        for code, (_name, rows) in SUBJECTS.items():
            stems = set()
            for topic, difficulty, stem, options, correct, explanation in rows:
                label = f"{code}: {stem[:40]}"
                self.assertTrue(topic and stem and explanation, label)
                self.assertIn(difficulty, {"easy", "medium", "hard"}, label)
                self.assertEqual(len(options), 4, label)
                self.assertEqual(len(set(options)), 4, f"duplicate options in {label}")
                self.assertIn(correct, range(4), label)
                self.assertNotIn(stem, stems, f"duplicate stem {label}")
                stems.add(stem)

    def test_each_subject_has_at_least_ten_questions(self):
        for code, (_name, rows) in SUBJECTS.items():
            self.assertGreaterEqual(len(rows), 10, code)


class SeedContentTests(TestCase):
    def test_seed_creates_published_original_questions(self):
        call_command("seed_content")
        total = sum(len(rows) for _n, rows in SUBJECTS.values())
        self.assertEqual(Question.objects.count(), total)
        self.assertEqual(Subject.objects.count(), len(SUBJECTS))
        for q in Question.objects.select_related("source").prefetch_related("options"):
            self.assertEqual(q.status, "published")
            self.assertEqual(q.source.rights_status, "original")
            self.assertEqual(q.options.filter(is_correct=True).count(), 1)
            self.assertEqual(q.options.count(), 4)

    def test_seed_is_idempotent(self):
        call_command("seed_content")
        call_command("seed_content")
        self.assertEqual(Question.objects.count(), sum(len(rows) for _n, rows in SUBJECTS.values()))

    def test_seed_creates_no_login_accounts(self):
        call_command("seed_content")
        for user in get_user_model().objects.all():
            self.assertFalse(user.is_active)
            self.assertFalse(user.has_usable_password())


    def test_correct_answers_are_spread_over_all_letters(self):
        call_command("seed_content")
        from apps.question_bank.models import QuestionOption
        counts = {k: QuestionOption.objects.filter(is_correct=True, key=k).count() for k in "ABCD"}
        total = sum(counts.values())
        for key, n in counts.items():
            self.assertGreaterEqual(n, total // 5, f"too few correct answers on {key}: {counts}")

    def test_spread_keeps_the_right_option_correct(self):
        from apps.core.management.commands.seed_content import spread
        options = ["w", "x", "y", "z"]
        for correct in range(4):
            for i in range(8):
                new, idx = spread(options, correct, i)
                self.assertEqual(new[idx], options[correct])
                self.assertEqual(sorted(new), sorted(options))

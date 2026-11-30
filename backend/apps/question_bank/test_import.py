from django.test import TestCase
from rest_framework.test import APIClient

from apps.question_bank.models import Question
from shared.testing import admin_payload, make_user, make_world

URL = "/api/v1/admin/questions/import/"


def row(world, text="Q?", **kw):
    p = admin_payload(world, **kw)
    p.pop("source")
    p["source_title"] = world.source.title
    p["stem"] = [{"type": "paragraph", "text": text}]
    return p


class ImportTests(TestCase):
    def setUp(self):
        self.world = make_world()
        self.client = APIClient()
        self.client.force_login(self.world.author)

    def post(self, rows, **kw):
        return self.client.post(URL, {"rows": rows, **kw}, format="json")

    def test_default_is_preview_and_writes_nothing(self):
        r = self.post([row(self.world, "A?"), row(self.world, "B?")])
        self.assertEqual(r.status_code, 200)
        d = r.json()["data"]
        self.assertEqual((d["dry_run"], d["valid"], d["imported"]), (True, 2, 0))
        self.assertEqual(Question.objects.count(), 0)

    def test_real_import_creates_drafts_only(self):
        d = self.post([row(self.world, "A?"), row(self.world, "B?")], dry_run=False).json()["data"]
        self.assertEqual(d["imported"], 2)
        self.assertEqual(set(Question.objects.values_list("status", flat=True)), {"draft"})

    def test_any_invalid_row_blocks_everything(self):
        bad = row(self.world, "C?")
        bad["options"][0]["is_correct"] = True  # now two correct answers
        d = self.post([row(self.world, "A?"), bad], dry_run=False).json()["data"]
        self.assertEqual((d["invalid"], d["imported"]), (1, 0))
        self.assertEqual(d["report"][1]["status"], "invalid")
        self.assertEqual(Question.objects.count(), 0)

    def test_duplicates_in_file_and_in_db_are_skipped(self):
        self.post([row(self.world, "A?")], dry_run=False)
        d = self.post([row(self.world, "A?"), row(self.world, "B?"), row(self.world, "B?")], dry_run=False).json()["data"]
        self.assertEqual((d["duplicate"], d["imported"]), (2, 1))

    def test_unknown_source_rejected(self):
        r = row(self.world)
        r["source_title"] = "Made up"
        d = self.post([r]).json()["data"]
        self.assertIn("source_title", d["report"][0]["errors"])

    def test_requires_add_permission(self):
        c = APIClient()
        c.force_login(make_user("s@example.com"))
        self.assertEqual(c.post(URL, {"rows": [row(self.world)]}, format="json").status_code, 403)

    def test_row_limit(self):
        self.assertEqual(self.post([row(self.world)] * 201).status_code, 422)

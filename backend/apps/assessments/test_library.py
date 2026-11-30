from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.assessments.models import ExamResult, ExamSession
from shared.testing import make_question, make_user, make_world


class LibraryTests(TestCase):
    def setUp(self):
        self.world = make_world()
        self.q = make_question(self.world, 2026)
        self.user = make_user()
        self.client = APIClient()
        self.client.force_login(self.user)

    def test_bookmark_lifecycle_is_idempotent_and_metadata_only(self):
        body = {"question_id": str(self.q.id)}
        self.assertEqual(self.client.post("/api/v1/bookmarks/", body, format="json").status_code, 201)
        self.assertEqual(self.client.post("/api/v1/bookmarks/", body, format="json").status_code, 200)
        listing = self.client.get("/api/v1/bookmarks/")
        self.assertEqual(len(listing.json()["data"]), 1)
        self.assertNotIn("stem", listing.content.decode())
        self.assertEqual(self.client.delete(f"/api/v1/bookmarks/{self.q.id}/").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/v1/bookmarks/{self.q.id}/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/bookmarks/").json()["data"], [])

    def test_cannot_bookmark_unpublished(self):
        draft = make_question(self.world, 2026, status="draft")
        r = self.client.post("/api/v1/bookmarks/", {"question_id": str(draft.id)}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_bookmarks_are_private(self):
        self.client.post("/api/v1/bookmarks/", {"question_id": str(self.q.id)}, format="json")
        other = APIClient()
        other.force_login(make_user("o@example.com"))
        self.assertEqual(other.get("/api/v1/bookmarks/").json()["data"], [])

    def test_history_lists_own_attempts_only(self):
        start = self.client.post("/api/v1/exams/sessions/", {"examination": "JAMB", "subject": "MTH", "count": 1}, format="json").json()["data"]
        self.client.post(f"/api/v1/exams/sessions/{start['id']}/submit/")
        self.client.post("/api/v1/practice/sessions/", {"examination": "JAMB", "subject": "MTH", "count": 1}, format="json")
        mine = self.client.get("/api/v1/history/").json()["data"]
        self.assertEqual((len(mine["exams"]), len(mine["practice"])), (1, 1))
        self.assertEqual(mine["practice"][0]["total"], 1)
        other = APIClient()
        other.force_login(make_user("o@example.com"))
        theirs = other.get("/api/v1/history/").json()["data"]
        self.assertEqual((theirs["exams"], theirs["practice"]), ([], []))

    def test_sweeper_closes_abandoned_exams_once(self):
        start = self.client.post("/api/v1/exams/sessions/", {"examination": "JAMB", "subject": "MTH", "count": 1}, format="json").json()["data"]
        ExamSession.objects.filter(pk=start["id"]).update(expires_at=timezone.now() - timedelta(minutes=5))
        out = StringIO()
        call_command("close_expired_exams", stdout=out)
        call_command("close_expired_exams", stdout=out)
        self.assertIn("Closed 1", out.getvalue())
        self.assertIn("Closed 0", out.getvalue())
        self.assertTrue(ExamResult.objects.get().auto_submitted)

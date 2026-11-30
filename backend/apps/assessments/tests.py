from django.test import TestCase
from rest_framework.test import APIClient

from apps.subscriptions.models import UsageRecord
from shared.testing import grant_pro, make_question, make_user, make_world

START = "/api/v1/practice/sessions/"


class PracticeTests(TestCase):
    def setUp(self):
        self.world = make_world(limit=2)
        self.user = make_user()
        self.client = APIClient()
        self.client.force_login(self.user)

    def start(self, **kw):
        body = {"examination": "JAMB", "subject": "MTH", "count": 5, **kw}
        return self.client.post(START, body, format="json")

    def options(self, session, i=0):
        item = session["items"][i]
        return item["question"]["id"], {o["key"]: o["id"] for o in item["question"]["options"]}

    def test_start_returns_no_key_or_explanation(self):
        make_question(self.world, 2026)
        r = self.start()
        self.assertEqual(r.status_code, 201)
        body = r.content.decode()
        for forbidden in ("is_correct", "explanation", "why_wrong", "correct_option"):
            self.assertNotIn(forbidden, body)
        self.assertIsNone(r.json()["data"]["items"][0]["feedback"])

    def test_correct_and_wrong_answers_scored_by_server(self):
        make_question(self.world, 2026, correct="B")
        make_question(self.world, 2025, correct="C")
        session = self.start().json()["data"]
        for i in range(2):
            qid, opts = self.options(session, i)
            q_year = session["items"][i]["question"]["year"]
            right = "B" if q_year == 2026 else "C"
            r = self.client.post(f"{START}{session['id']}/answers/", {"question_id": qid, "option_id": opts["A"]}, format="json")
            data = r.json()["data"]
            self.assertFalse(data["is_correct"])
            self.assertEqual(data["correct_option_key"], right)
            self.assertIn("explanation", data)

    def test_identical_resubmission_is_idempotent_and_conflict_is_rejected(self):
        make_question(self.world, 2026, correct="B")
        session = self.start().json()["data"]
        qid, opts = self.options(session)
        url = f"{START}{session['id']}/answers/"
        first = self.client.post(url, {"question_id": qid, "option_id": opts["B"]}, format="json")
        again = self.client.post(url, {"question_id": qid, "option_id": opts["B"]}, format="json")
        self.assertEqual((first.status_code, again.status_code), (201, 200))
        self.assertEqual(first.json()["data"], again.json()["data"])
        other = self.client.post(url, {"question_id": qid, "option_id": opts["A"]}, format="json")
        self.assertEqual(other.status_code, 409)
        self.assertEqual(other.json()["error"]["code"], "ALREADY_ANSWERED")

    def test_session_completes_when_all_answered_and_review_shows_feedback(self):
        make_question(self.world, 2026)
        session = self.start().json()["data"]
        qid, opts = self.options(session)
        self.client.post(f"{START}{session['id']}/answers/", {"question_id": qid, "option_id": opts["B"]}, format="json")
        detail = self.client.get(f"{START}{session['id']}/").json()["data"]
        self.assertEqual(detail["status"], "completed")
        self.assertTrue(detail["items"][0]["feedback"]["is_correct"])

    def test_other_users_session_is_hidden(self):
        make_question(self.world, 2026)
        session = self.start().json()["data"]
        intruder = APIClient()
        intruder.force_login(make_user("intruder@example.com"))
        self.assertEqual(intruder.get(f"{START}{session['id']}/").status_code, 404)
        qid, opts = self.options(session)
        r = intruder.post(f"{START}{session['id']}/answers/", {"question_id": qid, "option_id": opts["B"]}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_option_from_another_question_rejected(self):
        make_question(self.world, 2026)
        other = make_question(self.world, 2025)
        session = self.start(year=2026).json()["data"]
        qid, _ = self.options(session)
        foreign = other.options.first().id
        r = self.client.post(f"{START}{session['id']}/answers/", {"question_id": qid, "option_id": str(foreign)}, format="json")
        self.assertEqual(r.json()["error"]["code"], "INVALID_OPTION")

    def test_corrected_question_refuses_stale_answer(self):
        q = make_question(self.world, 2026)
        session = self.start().json()["data"]
        qid, opts = self.options(session)
        q.revision += 1
        q.save()
        r = self.client.post(f"{START}{session['id']}/answers/", {"question_id": qid, "option_id": opts["B"]}, format="json")
        self.assertEqual(r.json()["error"]["code"], "QUESTION_CHANGED")

    def test_pro_only_selection_is_forbidden_for_free_user(self):
        make_question(self.world, 2018)
        r = self.start()
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"]["code"], "PRO_REQUIRED")

    def test_pro_user_can_practise_old_years(self):
        make_question(self.world, 2018)
        grant_pro(self.user, self.world)
        self.assertEqual(self.start().status_code, 201)

    def test_limited_year_consumes_allowance_once_across_sessions(self):
        for _ in range(3):
            make_question(self.world, 2024)
        first = self.start(count=2)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(UsageRecord.objects.filter(user=self.user).count(), 2)
        second = self.start(count=5)  # only the 2 already-unlocked questions are eligible
        self.assertEqual(second.status_code, 201)
        self.assertEqual(len(second.json()["data"]["items"]), 2)
        self.assertEqual(UsageRecord.objects.filter(user=self.user).count(), 2)

    def test_unknown_subject_rejected(self):
        r = self.client.post(START, {"examination": "JAMB", "subject": "NOPE"}, format="json")
        self.assertEqual(r.status_code, 422)

    def test_requires_login(self):
        self.assertIn(APIClient().post(START, {}, format="json").status_code, (401, 403))

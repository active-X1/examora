from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.assessments.models import ExamResult, ExamSession
from shared.testing import make_question, make_user, make_world

EX = "/api/v1/exams/sessions/"


class ExamTests(TestCase):
    def setUp(self):
        self.world = make_world()
        self.qs = [make_question(self.world, 2026, correct="B") for _ in range(3)]
        self.user = make_user()
        self.client = APIClient()
        self.client.force_login(self.user)

    def start(self, **kw):
        return self.client.post(EX, {"examination": "JAMB", "subject": "MTH", "count": 3, **kw}, format="json")

    def answer(self, sid, qid, option_id, seq=1):
        return self.client.patch(f"{EX}{sid}/answers/", {"question_id": qid, "option_id": option_id, "seq": seq}, format="json")

    def opts(self, exam, i):
        q = exam["items"][i]["question"]
        return q["id"], {o["key"]: o["id"] for o in q["options"]}

    def test_start_is_server_timed_and_hides_keys(self):
        r = self.start(duration_seconds=999999)  # client duration is ignored
        self.assertEqual(r.status_code, 201)
        data = r.json()["data"]
        self.assertEqual(data["duration_seconds"], 3 * 90)
        self.assertLessEqual(data["seconds_remaining"], 270)
        for forbidden in ("is_correct", "explanation", "why_wrong", "correct_option"):
            self.assertNotIn(forbidden, r.content.decode())

    def test_duplicate_start_returns_same_session(self):
        a, b = self.start(), self.start()
        self.assertEqual((a.status_code, b.status_code), (201, 200))
        self.assertEqual(a.json()["data"]["id"], b.json()["data"]["id"])
        self.assertEqual(ExamSession.objects.count(), 1)

    def test_change_answer_and_stale_retry_ignored(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.assertEqual(self.answer(exam["id"], qid, o["A"], 1).json()["data"]["outcome"], "saved")
        self.assertEqual(self.answer(exam["id"], qid, o["B"], 2).json()["data"]["selected_option_id"], o["B"])
        late = self.answer(exam["id"], qid, o["A"], 1).json()["data"]  # delayed older request
        self.assertEqual((late["outcome"], late["selected_option_id"]), ("stale", o["B"]))

    def test_option_from_other_question_rejected(self):
        exam = self.start().json()["data"]
        qid, _ = self.opts(exam, 0)
        _, other = self.opts(exam, 1)
        r = self.answer(exam["id"], qid, other["A"])
        self.assertEqual(r.json()["error"]["code"], "INVALID_OPTION")

    def test_flag_toggle_and_state_survives_refresh(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.client.post(f"{EX}{exam['id']}/flag/", {"question_id": qid, "flagged": True}, format="json")
        self.answer(exam["id"], qid, o["C"])
        again = self.client.get(f"{EX}{exam['id']}/").json()["data"]
        item = next(i for i in again["items"] if i["question"]["id"] == qid)
        self.assertTrue(item["flagged"])
        self.assertEqual(item["selected_option_id"], o["C"])

    def test_submit_scores_on_server_and_is_idempotent(self):
        exam = self.start().json()["data"]
        for i in range(3):
            qid, o = self.opts(exam, i)
            self.answer(exam["id"], qid, o["B"] if i < 2 else o["A"])
        r1 = self.client.post(f"{EX}{exam['id']}/submit/", {"score": 3}, format="json")  # client score ignored
        r2 = self.client.post(f"{EX}{exam['id']}/submit/")
        self.assertEqual(r1.json()["data"]["score"], 2)
        self.assertEqual(r1.json()["data"]["percentage"], "66.67")
        self.assertEqual(r1.json()["data"], r2.json()["data"])
        self.assertEqual(ExamResult.objects.count(), 1)

    def test_cannot_mutate_after_submit(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.client.post(f"{EX}{exam['id']}/submit/")
        r = self.answer(exam["id"], qid, o["B"])
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "EXAM_NOT_IN_PROGRESS"))
        flag = self.client.post(f"{EX}{exam['id']}/flag/", {"question_id": qid, "flagged": True}, format="json")
        self.assertEqual(flag.status_code, 409)

    def test_expired_exam_rejects_answers_and_auto_submits_saved_ones(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.answer(exam["id"], qid, o["B"])
        ExamSession.objects.filter(pk=exam["id"]).update(expires_at=timezone.now() - timedelta(seconds=1))
        late = self.answer(exam["id"], qid, o["A"], 2)
        self.assertEqual(late.json()["error"]["code"], "EXAM_EXPIRED")
        state = self.client.get(f"{EX}{exam['id']}/").json()["data"]
        self.assertEqual((state["status"], state["seconds_remaining"]), ("submitted", 0))
        result = ExamResult.objects.get()
        self.assertTrue(result.auto_submitted)
        self.assertEqual(result.score, 1)

    def test_submit_after_expiry_is_marked_auto(self):
        exam = self.start().json()["data"]
        ExamSession.objects.filter(pk=exam["id"]).update(expires_at=timezone.now() - timedelta(seconds=5))
        self.assertTrue(self.client.post(f"{EX}{exam['id']}/submit/").json()["data"]["auto_submitted"])

    def test_review_only_after_submission_and_reveals_key(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.answer(exam["id"], qid, o["A"])
        early = self.client.get(f"/api/v1/results/{exam['id']}/review/")
        self.assertEqual(early.json()["error"]["code"], "EXAM_NOT_SUBMITTED")
        self.client.post(f"{EX}{exam['id']}/submit/")
        review = self.client.get(f"/api/v1/results/{exam['id']}/review/").json()["data"]
        by_pos = {r["position"]: r for r in review}
        self.assertEqual(by_pos[1]["status"], "wrong")
        self.assertEqual(by_pos[1]["correct_option_key"], "B")
        self.assertEqual(by_pos[2]["status"], "unanswered")
        self.assertTrue(by_pos[1]["explanation"])

    def test_other_users_cannot_touch_exam_or_result(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.client.post(f"{EX}{exam['id']}/submit/")
        intruder = APIClient()
        intruder.force_login(make_user("intruder@example.com"))
        for method, url in [
            ("get", f"{EX}{exam['id']}/"), ("post", f"{EX}{exam['id']}/submit/"),
            ("get", f"/api/v1/results/{exam['id']}/"), ("get", f"/api/v1/results/{exam['id']}/review/"),
        ]:
            self.assertEqual(getattr(intruder, method)(url).status_code, 404, url)
        r = intruder.patch(f"{EX}{exam['id']}/answers/", {"question_id": qid, "option_id": o["A"], "seq": 1}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_exam_respects_access_rules(self):
        make_question(self.world, 2018)
        type(self.qs[0]).objects.filter(year=2026).update(status="archived")
        r = self.client.post(EX, {"examination": "JAMB", "subject": "MTH", "count": 3}, format="json")
        self.assertEqual(r.json()["error"]["code"], "PRO_REQUIRED")

    def test_editing_options_keeps_answered_options(self):
        exam = self.start().json()["data"]
        qid, o = self.opts(exam, 0)
        self.answer(exam["id"], qid, o["A"])
        from apps.question_bank.models import Question
        Question.objects.filter(pk=qid).update(status="draft")
        staff = APIClient()
        staff.force_login(self.world.author)
        options = [
            {"key": k, "content": [{"type": "paragraph", "text": f"New {k}"}], "is_correct": k == "C", "display_order": i + 1}
            for i, k in enumerate("ABCD")
        ]
        r = staff.patch(f"/api/v1/admin/questions/{qid}/", {"options": options}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Question.objects.get(pk=qid).options.get(key="A").id.hex, o["A"].replace("-", ""))

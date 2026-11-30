from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.question_bank.models import EditorialAudit, Question, QuestionOption
from shared.testing import admin_payload, make_question, make_user, make_world

A = "/api/v1/admin/questions/"


class StudentPayloadTests(TestCase):
    def test_answer_key_and_explanation_never_in_student_payload(self):
        world = make_world()
        q = make_question(world, 2026)
        client = APIClient()
        client.force_login(make_user())
        body = client.get(f"/api/v1/questions/{q.id}/").content.decode()
        for forbidden in ("is_correct", "explanation", "why_wrong", "is wrong", "Because."):
            self.assertNotIn(forbidden, body)
        self.assertIn("Option A", body)


class PermissionTests(TestCase):
    def setUp(self):
        self.world = make_world()

    def test_student_cannot_use_admin_endpoints(self):
        c = APIClient()
        c.force_login(make_user())
        self.assertEqual(c.get(A).status_code, 403)
        self.assertEqual(c.post(A, admin_payload(self.world), format="json").status_code, 403)

    def test_staff_without_permission_is_denied(self):
        c = APIClient()
        c.force_login(make_user("staff@example.com", staff_perms=[]))
        self.assertEqual(c.post(A, admin_payload(self.world), format="json").status_code, 403)

    def test_author_cannot_publish_or_review(self):
        c = APIClient()
        c.force_login(self.world.author)
        q = make_question(self.world, status="approved")
        self.assertEqual(c.post(f"{A}{q.id}/publish/").status_code, 403)
        self.assertEqual(c.post(f"{A}{q.id}/review/", {"decision": "approved"}, format="json").status_code, 403)


class WorkflowTests(TestCase):
    def setUp(self):
        self.world = make_world()
        self.author, self.reviewer = APIClient(), APIClient()
        self.author.force_login(self.world.author)
        self.reviewer.force_login(self.world.reviewer)

    def create(self, **kw):
        r = self.author.post(A, admin_payload(self.world, **kw), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["data"]["id"]

    def approve(self, qid, **extra):
        body = {"decision": "approved", "answer_key_verified": True, "explanation_reviewed": True, **extra}
        return self.reviewer.post(f"{A}{qid}/review/", body, format="json")

    def test_full_happy_path_and_audit_trail(self):
        qid = self.create()
        self.assertEqual(self.author.post(f"{A}{qid}/submit-review/").status_code, 200)
        self.assertEqual(self.approve(qid).status_code, 200)
        r = self.reviewer.post(f"{A}{qid}/publish/")
        self.assertEqual(r.json()["data"]["status"], "published")
        actions = list(EditorialAudit.objects.filter(question_id=qid).order_by("id").values_list("action", flat=True))
        self.assertEqual(actions, ["created", "submitted_for_review", "review_approved", "published"])

    def test_cannot_publish_without_review(self):
        qid = self.create()
        self.assertEqual(self.reviewer.post(f"{A}{qid}/publish/").status_code, 409)

    def test_author_cannot_review_own_question(self):
        qid = self.create()
        self.author.post(f"{A}{qid}/submit-review/")
        self.world.author.user_permissions.add(*self.world.reviewer.user_permissions.all())
        r = self.author.post(f"{A}{qid}/review/", {"decision": "approved", "answer_key_verified": True, "explanation_reviewed": True}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"]["code"], "SEPARATE_REVIEWER_REQUIRED")

    def test_approval_requires_verification_flags(self):
        qid = self.create()
        self.author.post(f"{A}{qid}/submit-review/")
        r = self.reviewer.post(f"{A}{qid}/review/", {"decision": "approved"}, format="json")
        self.assertEqual(r.json()["error"]["code"], "REVIEW_INCOMPLETE")

    def test_unclear_rights_block_publication(self):
        qid = self.create()
        self.world.source.rights_status = "unknown"
        self.world.source.save()
        self.author.post(f"{A}{qid}/submit-review/")
        self.approve(qid)
        r = self.reviewer.post(f"{A}{qid}/publish/")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["error"]["code"], "RIGHTS_NOT_CLEARED")

    def test_payload_needs_exactly_one_correct_option(self):
        payload = admin_payload(self.world)
        for o in payload["options"]:
            o["is_correct"] = True
        self.assertEqual(self.author.post(A, payload, format="json").status_code, 400)

    def test_published_question_not_editable_and_correction_bumps_revision(self):
        qid = self.create()
        self.author.post(f"{A}{qid}/submit-review/")
        self.approve(qid)
        self.reviewer.post(f"{A}{qid}/publish/")
        self.assertEqual(self.author.patch(f"{A}{qid}/", {"year": 2025}, format="json").status_code, 409)
        r = self.reviewer.post(f"{A}{qid}/unpublish/", {"reason": "key error"}, format="json")
        self.assertEqual(r.json()["data"]["revision"], 2)
        # an approval for revision 1 cannot be reused to republish revision 2
        self.assertEqual(self.author.patch(f"{A}{qid}/", {"year": 2025}, format="json").status_code, 200)
        self.assertEqual(self.reviewer.post(f"{A}{qid}/publish/").status_code, 409)

    def test_answer_key_change_is_audited(self):
        qid = self.create(correct="B")
        payload = admin_payload(self.world, correct="C")
        self.assertEqual(self.author.patch(f"{A}{qid}/", {"options": payload["options"]}, format="json").status_code, 200)
        entry = EditorialAudit.objects.get(question_id=qid, action="answer_key_changed")
        self.assertEqual(entry.detail, {"from": "B", "to": "C"})

    @override_settings(EXAMORA_REQUIRE_SEPARATE_REVIEWER=False)
    def test_solo_mode_setting_allows_self_review(self):
        qid = self.create()
        self.author.post(f"{A}{qid}/submit-review/")
        self.world.author.user_permissions.add(*self.world.reviewer.user_permissions.all())
        self.assertEqual(
            self.author.post(f"{A}{qid}/review/", {"decision": "approved", "answer_key_verified": True, "explanation_reviewed": True}, format="json").status_code,
            200,
        )


class ConstraintTests(TestCase):
    def test_db_rejects_two_correct_options(self):
        q = make_question(make_world(), status="draft")
        with self.assertRaises(IntegrityError), transaction.atomic():
            QuestionOption.objects.filter(question=q).update(is_correct=True)

    def test_audit_is_append_only(self):
        q = make_question(make_world(), status="draft")
        entry = EditorialAudit.objects.create(actor=None, action="x", question=q, revision=1)
        entry.action = "y"
        with self.assertRaises(RuntimeError):
            entry.save()
        with self.assertRaises(RuntimeError):
            entry.delete()
        self.assertEqual(Question.objects.count(), 1)

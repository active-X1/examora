import re
from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerificationCode, User
from apps.accounts.verification import MAX_ATTEMPTS
from shared.testing import PASSWORD, make_user

REGISTER = "/api/v1/auth/native/register/"
LOGIN = "/api/v1/auth/native/login/"
VERIFY = "/api/v1/auth/native/verify-email/"
RESEND = "/api/v1/auth/native/resend-code/"


@override_settings(EMAIL_VERIFICATION_REQUIRED=True)
class VerificationTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)

    def _register(self, email="new@example.com"):
        return self.client.post(REGISTER, {"email": email, "password": PASSWORD, "display_name": "Ada"}, format="json")

    def _code(self):
        return re.search(r"code is (\d{6})", mail.outbox[-1].body).group(1)

    def _verify(self, email, code):
        return self.client.post(VERIFY, {"email": email, "code": code}, format="json")

    def test_register_sends_code_and_gives_no_token(self):
        r = self._register()
        self.assertEqual(r.status_code, 201)
        data = r.json()["data"]
        self.assertTrue(data["verification_required"])
        self.assertNotIn("token", data)
        self.assertFalse(User.objects.get(email="new@example.com").is_active)
        self.assertEqual(len(mail.outbox), 1)
        self.assertRegex(self._code(), r"^\d{6}$")

    def test_code_is_not_stored_in_plain_text(self):
        self._register()
        row = EmailVerificationCode.objects.get()
        self.assertNotEqual(row.code_hash, self._code())
        self.assertEqual(len(row.code_hash), 64)

    def test_unverified_user_cannot_sign_in_and_gets_a_new_code(self):
        self._register()
        EmailVerificationCode.objects.update(created_at=timezone.now() - timedelta(minutes=1))
        r = self.client.post(LOGIN, {"email": "new@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"]["code"], "EMAIL_NOT_VERIFIED")
        self.assertEqual(len(mail.outbox), 2)

    def test_wrong_password_for_unverified_user_stays_generic(self):
        self._register()
        r = self.client.post(LOGIN, {"email": "new@example.com", "password": "wrong-password-1"}, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["error"]["code"], "INVALID_CREDENTIALS")

    def test_correct_code_activates_and_returns_token(self):
        self._register()
        r = self._verify("new@example.com", self._code())
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["data"]["token"])
        self.assertTrue(User.objects.get(email="new@example.com").is_active)
        ok = self.client.post(LOGIN, {"email": "new@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(ok.status_code, 200)

    def test_code_works_only_once(self):
        self._register()
        code = self._code()
        self.assertEqual(self._verify("new@example.com", code).status_code, 200)
        self.assertEqual(self._verify("new@example.com", code).status_code, 400)

    def test_wrong_code_is_rejected(self):
        self._register()
        wrong = "000000" if self._code() != "000000" else "111111"
        r = self._verify("new@example.com", wrong)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], "INVALID_CODE")
        self.assertFalse(User.objects.get(email="new@example.com").is_active)

    def test_five_wrong_guesses_burn_the_code(self):
        self._register()
        code = self._code()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(MAX_ATTEMPTS):
            self._verify("new@example.com", wrong)
        self.assertEqual(self._verify("new@example.com", code).status_code, 400)

    def test_expired_code_is_rejected(self):
        self._register()
        EmailVerificationCode.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self._verify("new@example.com", self._code()).status_code, 400)

    def test_resend_replaces_the_old_code_and_respects_cooldown(self):
        self._register()
        first = self._code()
        self.client.post(RESEND, {"email": "new@example.com"}, format="json")
        self.assertEqual(len(mail.outbox), 1)  # inside the cooldown: nothing new is sent
        EmailVerificationCode.objects.update(created_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.client.post(RESEND, {"email": "new@example.com"}, format="json").status_code, 200)
        self.assertEqual(len(mail.outbox), 2)
        second = self._code()
        self.assertEqual(EmailVerificationCode.objects.count(), 1)
        if second != first:  # (a repeat of the same random code is possible but astronomically rare)
            self.assertEqual(self._verify("new@example.com", first).status_code, 400)
        self.assertEqual(self._verify("new@example.com", second).status_code, 200)

    def test_resend_does_not_reveal_whether_an_email_exists(self):
        a = self.client.post(RESEND, {"email": "nobody@example.com"}, format="json")
        self.assertEqual((a.status_code, a.json()["data"]), (200, {"sent": True}))
        self.assertEqual(len(mail.outbox), 0)

    def test_deactivated_account_is_not_treated_as_unverified(self):
        user = make_user("gone@example.com")
        user.is_active = False
        user.save()
        r = self.client.post(LOGIN, {"email": "gone@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.json()["error"]["code"], "INVALID_CREDENTIALS")
        self.assertEqual(self._verify("gone@example.com", "123456").status_code, 400)


class VerificationOffTests(TestCase):
    @override_settings(EMAIL_VERIFICATION_REQUIRED=False)
    def test_register_gives_token_straight_away_when_not_required(self):
        r = APIClient().post(REGISTER, {"email": "a@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["data"]["token"])


class ProfileUpdateTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user("p@example.com")
        self.client.force_authenticate(self.user)

    def test_patch_changes_display_name_only(self):
        r = self.client.patch("/api/v1/auth/me/", {"display_name": "  Ada L  ", "is_staff": True, "email": "x@y.z"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.display_name, "Ada L")
        self.assertFalse(self.user.is_staff)
        self.assertEqual(self.user.email, "p@example.com")

    def test_patch_rejects_too_long_name(self):
        self.assertEqual(self.client.patch("/api/v1/auth/me/", {"display_name": "a" * 81}, format="json").status_code, 400)

    def test_patch_needs_login(self):
        r = APIClient().patch("/api/v1/auth/me/", {"display_name": "x"}, format="json")
        self.assertIn(r.status_code, (401, 403))

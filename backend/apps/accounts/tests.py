from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from shared.testing import PASSWORD, make_user, make_world


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_logs_in_and_normalises_email(self):
        r = self.client.post("/api/v1/auth/register/", {"email": "New@Example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["data"]["email"], "new@example.com")
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 200)

    def test_register_cannot_set_staff_flags(self):
        self.client.post("/api/v1/auth/register/", {"email": "x@example.com", "password": PASSWORD, "is_staff": True, "is_superuser": True}, format="json")
        user = User.objects.get(email="x@example.com")
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_duplicate_email_is_case_insensitive(self):
        make_user("dup@example.com")
        r = self.client.post("/api/v1/auth/register/", {"email": "DUP@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], "VALIDATION_ERROR")

    def test_weak_password_rejected(self):
        r = self.client.post("/api/v1/auth/register/", {"email": "w@example.com", "password": "12345678"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_failure_is_generic(self):
        make_user("a@example.com")
        r1 = self.client.post("/api/v1/auth/login/", {"email": "a@example.com", "password": "wrong-password-1"}, format="json")
        r2 = self.client.post("/api/v1/auth/login/", {"email": "nobody@example.com", "password": "wrong-password-1"}, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (401, 401))
        self.assertEqual(r1.json()["error"]["message"], r2.json()["error"]["message"])

    def test_login_requires_csrf_token(self):
        make_user("a@example.com")
        strict = APIClient(enforce_csrf_checks=True)
        r = strict.post("/api/v1/auth/login/", {"email": "a@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 403)
        token = strict.get("/api/v1/auth/csrf/").json()["data"]["csrf_token"]
        r = strict.post("/api/v1/auth/login/", {"email": "a@example.com", "password": PASSWORD}, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 200)

    def test_me_requires_authentication(self):
        r = self.client.get("/api/v1/auth/me/")
        self.assertIn(r.status_code, (401, 403))
        self.assertIn("error", r.json())

    def test_logout_ends_session(self):
        user = make_user()
        self.client.force_login(user)
        self.assertEqual(self.client.post("/api/v1/auth/logout/").status_code, 200)
        self.assertIn(self.client.get("/api/v1/auth/me/").status_code, (401, 403))

    def test_select_subjects_only_offered(self):
        world = make_world()
        user = make_user()
        self.client.force_login(user)
        ok = self.client.put("/api/v1/me/subjects/", {"examination": "JAMB", "subjects": ["mth"]}, format="json")
        self.assertEqual(ok.status_code, 200)
        bad = self.client.put("/api/v1/me/subjects/", {"examination": "JAMB", "subjects": ["XXX"]}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(world.subject.code, "MTH")


class PasswordResetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user("reset@example.com")

    def link_params(self):
        body = mail.outbox[0].body
        query = body.split("reset-password?")[1].split()[0]
        return dict(p.split("=") for p in query.split("&"))

    def test_same_response_for_known_and_unknown_email(self):
        a = self.client.post("/api/v1/auth/password-reset/", {"email": "reset@example.com"}, format="json")
        b = self.client.post("/api/v1/auth/password-reset/", {"email": "nobody@example.com"}, format="json")
        self.assertEqual((a.status_code, a.json()), (b.status_code, b.json()))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["reset@example.com"])

    def test_confirm_sets_new_password_and_token_is_single_use(self):
        self.client.post("/api/v1/auth/password-reset/", {"email": "reset@example.com"}, format="json")
        params = self.link_params()
        new = "Another-Str0ng-pass!"
        ok = self.client.post("/api/v1/auth/password-reset/confirm/", {**params, "password": new}, format="json")
        self.assertEqual(ok.status_code, 200)
        login = self.client.post("/api/v1/auth/login/", {"email": "reset@example.com", "password": new}, format="json")
        self.assertEqual(login.status_code, 200)
        again = self.client.post("/api/v1/auth/password-reset/confirm/", {**params, "password": "Yet-Another-Pass-9"}, format="json")
        self.assertEqual(again.json()["error"]["code"], "INVALID_RESET_LINK")

    def test_weak_password_and_bad_links_rejected(self):
        self.client.post("/api/v1/auth/password-reset/", {"email": "reset@example.com"}, format="json")
        params = self.link_params()
        weak = self.client.post("/api/v1/auth/password-reset/confirm/", {**params, "password": "12345678"}, format="json")
        self.assertEqual(weak.json()["error"]["code"], "WEAK_PASSWORD")
        bad = self.client.post("/api/v1/auth/password-reset/confirm/", {"uid": "zzz", "token": "x", "password": "Another-Str0ng-pass!"}, format="json")
        self.assertEqual(bad.json()["error"]["code"], "INVALID_RESET_LINK")

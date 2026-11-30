import re

from django.core import mail
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.accounts.models import User
from shared.testing import PASSWORD, make_user

LOGIN = "/api/v1/auth/native/login/"
NEW_PASSWORD = "An0ther-strong-pass!"


class NativeAuthTests(TestCase):
    def setUp(self):
        # enforce_csrf_checks proves the app endpoints really work without any cookie or CSRF token
        self.client = APIClient(enforce_csrf_checks=True)

    def _login(self, email="a@example.com"):
        make_user(email)
        return self.client.post(LOGIN, {"email": email, "password": PASSWORD}, format="json")

    def _post_login(self, client, url, email, password):
        return client.post(url, {"email": email, "password": password}, format="json")

    def _authed(self, token):
        c = APIClient(enforce_csrf_checks=True)
        c.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return c

    def test_login_returns_token_and_user_without_csrf(self):
        r = self._login()
        self.assertEqual(r.status_code, 200)
        data = r.json()["data"]
        self.assertTrue(data["token"])
        self.assertEqual(data["user"]["email"], "a@example.com")

    def test_login_sets_no_cookies(self):
        r = self._login()
        self.assertEqual(len(r.cookies), 0)

    def test_token_authenticates_requests_without_session_or_csrf(self):
        token = self._login().json()["data"]["token"]
        client = self._authed(token)
        self.assertEqual(client.get("/api/v1/auth/me/").status_code, 200)
        self.assertEqual(client.post("/api/v1/auth/logout/").status_code, 200)

    def test_wrong_password_is_generic(self):
        make_user("a@example.com")
        r1 = self._post_login(self.client, LOGIN, "a@example.com", "wrong-password-1")
        r2 = self._post_login(self.client, LOGIN, "nobody@example.com", "wrong-password-1")
        self.assertEqual((r1.status_code, r2.status_code), (401, 401))
        self.assertEqual(r1.json()["error"]["message"], r2.json()["error"]["message"])

    def test_register_returns_token_and_cannot_set_staff_flags(self):
        r = self.client.post(
            "/api/v1/auth/native/register/",
            {"email": "New@Example.com", "password": PASSWORD, "is_staff": True, "is_superuser": True},
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["data"]["token"])
        user = User.objects.get(email="new@example.com")
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_logout_revokes_the_token(self):
        token = self._login().json()["data"]["token"]
        client = self._authed(token)
        client.post("/api/v1/auth/logout/")
        self.assertFalse(Token.objects.filter(key=token).exists())
        self.assertIn(client.get("/api/v1/auth/me/").status_code, (401, 403))

    def test_invalid_token_is_rejected(self):
        self.assertIn(self._authed("not-a-real-token").get("/api/v1/auth/me/").status_code, (401, 403))

    def test_web_login_still_requires_csrf(self):
        make_user("a@example.com")
        r = self._post_login(self.client, "/api/v1/auth/login/", "a@example.com", PASSWORD)
        self.assertEqual(r.status_code, 403)


class NativePasswordResetTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)

    def _request_code(self, email):
        r = self.client.post("/api/v1/auth/native/password-reset/", {"email": email}, format="json")
        self.assertEqual(r.status_code, 200)
        return r

    def _code_for(self, email):
        self._request_code(email)
        return re.search(r"code: (\S+)", mail.outbox[-1].body).group(1)

    def _confirm(self, code, password):
        url = "/api/v1/auth/native/password-reset/confirm/"
        return self.client.post(url, {"code": code, "password": password}, format="json")

    def test_unknown_email_gets_same_answer_and_no_mail(self):
        make_user("a@example.com")
        known = self._request_code("a@example.com").json()
        unknown = self._request_code("nobody@example.com").json()
        self.assertEqual(known, unknown)
        self.assertEqual(len(mail.outbox), 1)

    def test_full_reset_flow_changes_password_and_revokes_tokens(self):
        make_user("a@example.com")
        login = self.client.post(LOGIN, {"email": "a@example.com", "password": PASSWORD}, format="json")
        old_token = login.json()["data"]["token"]
        r = self._confirm(self._code_for("a@example.com"), NEW_PASSWORD)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Token.objects.filter(key=old_token).exists())
        again = self.client.post(LOGIN, {"email": "a@example.com", "password": NEW_PASSWORD}, format="json")
        self.assertEqual(again.status_code, 200)

    def test_code_works_once_only(self):
        make_user("a@example.com")
        code = self._code_for("a@example.com")
        self.assertEqual(self._confirm(code, NEW_PASSWORD).status_code, 200)
        again = self._confirm(code, "Yet-another-pass-9!")
        self.assertEqual(again.status_code, 400)
        self.assertEqual(again.json()["error"]["code"], "INVALID_RESET_LINK")

    def test_bad_code_is_rejected(self):
        self.assertEqual(self._confirm("garbage", NEW_PASSWORD).status_code, 400)

    def test_weak_new_password_is_rejected(self):
        make_user("a@example.com")
        r = self._confirm(self._code_for("a@example.com"), "12345678")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], "WEAK_PASSWORD")

import json
import urllib.error
from unittest.mock import MagicMock, patch

from django.core.mail import EmailMessage
from django.test import SimpleTestCase, override_settings

from shared.brevo_backend import BrevoEmailBackend


@override_settings(BREVO_API_KEY="secret-key", DEFAULT_FROM_EMAIL="EXAMORA <no-reply@examora.app>")
class BrevoBackendTests(SimpleTestCase):
    @patch("urllib.request.urlopen")
    def test_sends_json_to_brevo_with_api_key_header(self, urlopen):
        urlopen.return_value.__enter__.return_value = MagicMock()
        sent = BrevoEmailBackend().send_messages([EmailMessage("Hi", "Body", None, ["to@example.com"])])
        self.assertEqual(sent, 1)
        request = urlopen.call_args[0][0]
        self.assertEqual(request.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(request.get_header("Api-key"), "secret-key")
        body = json.loads(request.data)
        self.assertEqual(body["to"], [{"email": "to@example.com"}])
        self.assertEqual(body["sender"], {"email": "no-reply@examora.app", "name": "EXAMORA"})
        self.assertEqual((body["subject"], body["textContent"]), ("Hi", "Body"))

    @patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down"))
    def test_failure_raises_unless_fail_silently(self, _urlopen):
        message = EmailMessage("Hi", "Body", None, ["to@example.com"])
        with self.assertRaises(urllib.error.URLError):
            BrevoEmailBackend().send_messages([message])
        self.assertEqual(BrevoEmailBackend(fail_silently=True).send_messages([message]), 0)

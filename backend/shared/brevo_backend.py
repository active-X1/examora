"""Django email backend that sends through Brevo's HTTPS API (works where SMTP ports are blocked)."""
import json
import logging
import urllib.error
import urllib.request
from email.utils import parseaddr

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class BrevoEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages:
            name, address = parseaddr(message.from_email or settings.DEFAULT_FROM_EMAIL)
            sender = {"email": address, **({"name": name} if name else {})}
            payload = {
                "sender": sender,
                "to": [{"email": to} for to in message.to],
                "subject": message.subject,
                "textContent": message.body,
            }
            request = urllib.request.Request(
                BREVO_URL, data=json.dumps(payload).encode(), method="POST",
                headers={"api-key": settings.BREVO_API_KEY, "Content-Type": "application/json", "accept": "application/json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=15):  # noqa: S310 (fixed https URL)
                    sent += 1
            except (urllib.error.URLError, TimeoutError) as exc:
                logger.warning("Brevo send failed: %s", type(exc).__name__)  # never log recipients or the body
                if not self.fail_silently:
                    raise
        return sent

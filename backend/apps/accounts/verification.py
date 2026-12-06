"""Email confirmation codes for sign-up."""
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import EmailVerificationCode

logger = logging.getLogger(__name__)
CODE_LIFETIME = timedelta(minutes=15)
MAX_ATTEMPTS = 5
RESEND_COOLDOWN = timedelta(seconds=30)


def _hash(user, code: str) -> str:
    return hashlib.sha256(f"{settings.SECRET_KEY}:{user.pk}:{code}".encode()).hexdigest()


def issue_code(user) -> bool:
    """Create and email a fresh code. Returns False when a code was sent a moment ago (resend cooldown)."""
    latest = user.verification_codes.first()
    if latest and timezone.now() - latest.created_at < RESEND_COOLDOWN:
        return False
    code = f"{secrets.randbelow(10**6):06d}"
    with transaction.atomic():
        user.verification_codes.all().delete()  # only the newest code works
        EmailVerificationCode.objects.create(
            user=user, code_hash=_hash(user, code), expires_at=timezone.now() + CODE_LIFETIME)
    body = (
        f"Your EXAMORA verification code is {code}\n\n"
        "It expires in 15 minutes. If you did not create an EXAMORA account, you can ignore this email."
    )
    try:
        send_mail("Your EXAMORA verification code", body, None, [user.email])
    except Exception:
        logger.exception("Could not send verification email")  # the user can ask for a new code
    return True


def check_code(user, code: str) -> bool:
    """True once, for the right unexpired code. Five wrong guesses burn the code."""
    with transaction.atomic():
        row = user.verification_codes.select_for_update().first()
        if row is None or row.expires_at <= timezone.now() or row.attempts >= MAX_ATTEMPTS:
            return False
        row.attempts += 1
        row.save(update_fields=["attempts"])
        if not hmac.compare_digest(row.code_hash, _hash(user, (code or "").strip())):
            return False
        user.verification_codes.all().delete()
        return True

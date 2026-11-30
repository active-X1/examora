import os

from .base import *  # noqa: F403

DEBUG = False
if SECRET_KEY.startswith("unsafe-"):  # noqa: F405
    raise RuntimeError("DJANGO_SECRET_KEY must be set to a strong secret in production.")
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # Render terminates TLS at its proxy
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

if os.getenv("DATABASE_SSL", "true").lower() == "true":  # noqa: F405
    DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = "require"  # noqa: F405

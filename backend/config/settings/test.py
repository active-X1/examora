from .base import *  # noqa: F403

DEBUG = False
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # fast; tests only
EXAMORA_REQUIRE_SEPARATE_REVIEWER = True
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {"user": "10000/min", "auth": "10000/min", "ai": "10000/min"}}  # noqa: F405
EXAMORA_ALL_FREE = False  # existing tests cover the paywall rules; the free-for-now switch has its own tests

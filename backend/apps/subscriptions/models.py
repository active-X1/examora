import uuid

from django.conf import settings
from django.db import models


class AccessRule(models.Model):
    """Year-based access policy, expressed relative to Examination.latest_year.

    years_back 0 = latest year, 1 = the year before, and so on. A question whose year matches no
    enabled rule is Pro-only (deny by default). Rolling forward = edit Examination.latest_year.
    """

    class Tier(models.TextChoices):
        FREE = "free", "Full free access"
        LIMITED = "limited", "Limited free allowance"
        PRO = "pro", "Pro only"

    examination = models.ForeignKey("examinations.Examination", on_delete=models.CASCADE, related_name="access_rules")
    years_back_min = models.PositiveSmallIntegerField()
    years_back_max = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Blank = open-ended.")
    tier = models.CharField(max_length=10, choices=Tier.choices)
    # Unique questions per (user, subject, year). Scope is an UNCONFIRMED product decision;
    # see docs/access-control.md. Allowance does not reset by season in this first version.
    free_question_limit = models.PositiveSmallIntegerField(null=True, blank=True)
    enabled = models.BooleanField(default=True)
    policy_version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["years_back_min"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(years_back_max__isnull=True) | models.Q(years_back_max__gte=models.F("years_back_min")),
                name="rule_range_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(tier="limited") | models.Q(free_question_limit__isnull=False),
                name="limited_rule_needs_limit",
            ),
        ]


class Entitlement(models.Model):
    """Explicit, scoped, expiring Pro access. Never reduced to an is_pro boolean."""

    class Status(models.TextChoices):
        ACTIVE = "active"
        REVOKED = "revoked"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="entitlements")
    examination = models.ForeignKey("examinations.Examination", on_delete=models.PROTECT)
    season = models.ForeignKey("examinations.ExaminationSeason", on_delete=models.PROTECT)
    starts_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    # Payment linkage arrives with the payments milestone; "manual" grants are staff-only.
    source = models.CharField(max_length=20, default="manual")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "status", "starts_at", "expires_at"])]
        constraints = [
            models.CheckConstraint(condition=models.Q(expires_at__gt=models.F("starts_at")), name="entitlement_expiry_after_start")
        ]


class UsageRecord(models.Model):
    """A unique question a user has been served from a limited-allowance year.

    The unique (user, question) constraint is what makes refreshes/reopens free.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    question = models.ForeignKey("question_bank.Question", on_delete=models.CASCADE, related_name="+")
    subject = models.ForeignKey("examinations.Subject", on_delete=models.PROTECT, related_name="+")
    year = models.PositiveSmallIntegerField()
    first_accessed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "question"], name="uniq_usage_user_question")]
        indexes = [models.Index(fields=["user", "subject", "year"])]

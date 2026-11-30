from django.db import models


class Examination(models.Model):
    code = models.CharField(max_length=20, unique=True)  # e.g. "JAMB"
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    # Anchor for year-based access rules. Rolling the platform forward = changing this value
    # (admin data), never code. Null means "no anchor yet" and every year is treated as Pro.
    latest_year = models.PositiveSmallIntegerField(null=True, blank=True)

    def __str__(self):
        return self.code


class ExaminationSeason(models.Model):
    """A period that scopes Pro entitlements. Distinct from curriculum versions."""

    class Status(models.TextChoices):
        UPCOMING = "upcoming"
        ACTIVE = "active"
        CLOSED = "closed"

    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="seasons")
    code = models.CharField(max_length=30)
    name = models.CharField(max_length=120)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UPCOMING)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["examination", "code"], name="uniq_season_code_per_exam"),
            models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="season_ends_after_start"),
        ]

    def __str__(self):
        return f"{self.examination.code} {self.code}"


class Subject(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class ExaminationSubject(models.Model):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["examination", "subject"], name="uniq_exam_subject")]

from django.db import transaction
from django.db.models import F, ProtectedError
from rest_framework import serializers

from apps.examinations.models import Examination, Subject
from shared.exceptions import ApiError
from shared.validators import validate_content_blocks

from .models import EditorialAudit, Question, QuestionOption, QuestionReview, Topic


# ---------- student-facing (explicit allow-list; no is_correct / explanation / why_wrong) ----------
class PublicOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionOption
        fields = ["id", "key", "content"]


class PublicQuestionSerializer(serializers.ModelSerializer):
    subject = serializers.CharField(source="subject.code")
    topic = serializers.CharField(source="topic.slug", default=None)
    options = PublicOptionSerializer(many=True)

    class Meta:
        model = Question
        fields = ["id", "subject", "topic", "year", "difficulty", "stem", "options"]


class QuestionListItemSerializer(serializers.ModelSerializer):
    """Metadata only: no stem, no options, so listing can never leak restricted content."""

    subject = serializers.CharField(source="subject.code")
    topic = serializers.CharField(source="topic.slug", default=None)

    class Meta:
        model = Question
        fields = ["id", "subject", "topic", "year", "difficulty"]


# ---------- staff-facing ----------
class AdminOptionSerializer(serializers.ModelSerializer):
    content = serializers.JSONField(validators=[validate_content_blocks])
    why_wrong = serializers.JSONField(required=False, allow_null=True, validators=[])

    class Meta:
        model = QuestionOption
        fields = ["id", "key", "content", "is_correct", "why_wrong", "display_order"]
        read_only_fields = ["id"]


class AdminQuestionSerializer(serializers.ModelSerializer):
    options = AdminOptionSerializer(many=True)
    examination = serializers.SlugRelatedField(slug_field="code", queryset=Examination.objects.all())
    subject = serializers.SlugRelatedField(slug_field="code", queryset=Subject.objects.all())
    topic = serializers.SlugRelatedField(slug_field="slug", queryset=Topic.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Question
        fields = [
            "id", "examination", "subject", "topic", "year", "difficulty", "stem", "explanation",
            "source", "status", "revision", "options", "published_at",
        ]
        read_only_fields = ["id", "status", "revision", "published_at"]

    def validate_options(self, options):
        keys = [o["key"].upper() for o in options]
        orders = [o["display_order"] for o in options]
        if len(set(keys)) != len(keys) or len(set(orders)) != len(orders):
            raise serializers.ValidationError("Option keys and display orders must be unique.")
        if sum(1 for o in options if o.get("is_correct")) != 1:
            raise serializers.ValidationError("Exactly one option must be marked correct.")
        if len(options) < 2:
            raise serializers.ValidationError("At least two options are required.")
        return options

    def validate(self, attrs):
        topic, subject = attrs.get("topic"), attrs.get("subject") or getattr(self.instance, "subject", None)
        if topic and subject and topic.subject_id != subject.id:
            raise serializers.ValidationError({"topic": "Topic does not belong to this subject."})
        return attrs

    @transaction.atomic
    def create(self, validated):
        options = validated.pop("options")
        question = Question.objects.create(created_by=self.context["request"].user, **validated)
        self._write_options(question, options)
        EditorialAudit.objects.create(
            actor=self.context["request"].user, action="created", question=question, revision=question.revision
        )
        return question

    @transaction.atomic
    def update(self, instance, validated):
        if instance.status != Question.Status.DRAFT:
            raise ApiError("NOT_EDITABLE", "Only draft questions can be edited. Unpublish for correction first.", 409)
        options = validated.pop("options", None)
        for attr, value in validated.items():
            setattr(instance, attr, value)
        instance.save()
        if options is not None:
            old_key = instance.options.filter(is_correct=True).values_list("key", flat=True).first()
            self._sync_options(instance, options)
            new_key = next(o["key"].upper() for o in options if o.get("is_correct"))
            if old_key != new_key:
                EditorialAudit.objects.create(
                    actor=self.context["request"].user, action="answer_key_changed", question=instance,
                    revision=instance.revision, detail={"from": old_key, "to": new_key},
                )
        EditorialAudit.objects.create(
            actor=self.context["request"].user, action="edited", question=instance, revision=instance.revision
        )
        return instance

    @staticmethod
    def _sync_options(question, options):
        """Update options in place by key so student answers that reference them are never orphaned."""
        existing = {o.key: o for o in question.options.all()}
        # Two-phase: clear the unique "one correct" and display-order slots before reassigning.
        question.options.update(is_correct=False, display_order=F("display_order") + 1000)
        wanted = set()
        for o in options:
            key = o["key"].upper()
            wanted.add(key)
            opt = existing.get(key) or QuestionOption(question=question, key=key)
            opt.content, opt.is_correct = o["content"], bool(o.get("is_correct"))
            opt.why_wrong, opt.display_order = o.get("why_wrong"), o["display_order"]
            opt.save()
        for key, opt in existing.items():
            if key not in wanted:
                try:
                    opt.delete()
                except ProtectedError:
                    raise ApiError("OPTION_IN_USE", f"Option {key} has student answers and cannot be removed.", 409) from None

    @staticmethod
    def _write_options(question, options):
        QuestionOption.objects.bulk_create(
            QuestionOption(
                question=question,
                key=o["key"].upper(),
                content=o["content"],
                is_correct=bool(o.get("is_correct")),
                why_wrong=o.get("why_wrong"),
                display_order=o["display_order"],
            )
            for o in options
        )


class ReviewInputSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=QuestionReview.Decision.choices)
    answer_key_verified = serializers.BooleanField(default=False)
    explanation_reviewed = serializers.BooleanField(default=False)
    notes = serializers.CharField(required=False, allow_blank=True, max_length=2000)

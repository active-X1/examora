from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.examinations.models import Examination, ExaminationSubject

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    display_name = serializers.CharField(max_length=80, required=False, allow_blank=True)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        # Mass-assignment safe: only these fields can ever reach create_user.
        candidate = User(email=attrs["email"], display_name=attrs.get("display_name", ""))
        validate_password(attrs["password"], user=candidate)
        return attrs

    def create(self, validated):
        return User.objects.create_user(
            email=validated["email"],
            password=validated["password"],
            display_name=validated.get("display_name", ""),
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "display_name", "is_staff"]
        read_only_fields = fields


class MySubjectsSerializer(serializers.Serializer):
    examination = serializers.SlugRelatedField(slug_field="code", queryset=Examination.objects.filter(is_active=True))
    subjects = serializers.ListField(child=serializers.CharField(), allow_empty=False, max_length=8)

    def validate(self, attrs):
        exam = attrs["examination"]
        codes = list(dict.fromkeys(c.strip().upper() for c in attrs["subjects"]))
        offered = set(
            ExaminationSubject.objects.filter(
                examination=exam, is_active=True, subject__is_active=True, subject__code__in=codes
            ).values_list("subject__code", flat=True)
        )
        unknown = [c for c in codes if c not in offered]
        if unknown:
            raise serializers.ValidationError({"subjects": f"Not offered for {exam.code}: {', '.join(unknown)}"})
        attrs["subjects"] = codes
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class NativePasswordResetConfirmSerializer(serializers.Serializer):
    code = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class VerifyEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=12)


class ResendCodeSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ProfileUpdateSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=80, allow_blank=True, trim_whitespace=True)

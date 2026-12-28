from django.conf import settings
from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from .models import AccountOption, FinancialProfile, QualifyingOption, User


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=80)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    privacy_seen = serializers.BooleanField()

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email already has an account. Log in instead.")
        return value

    def validate_privacy_seen(self, value):
        if not value:
            raise serializers.ValidationError("Read the privacy notice, then tick the box.")
        return value

    def validate(self, data):
        user = User(email=data["email"], first_name=data["first_name"])
        try:
            password_validation.validate_password(data["password"], user)
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": e.messages})
        return data

    def create(self, data):
        data.pop("privacy_seen")
        return User.objects.create_user(**data, privacy_version=settings.PRIVACY_VERSION, privacy_seen_at=timezone.now())


class ProfileSerializer(serializers.ModelSerializer):
    current_account = serializers.PrimaryKeyRelatedField(queryset=AccountOption.objects.all(), allow_null=True, required=False)

    class Meta:
        model = FinancialProfile
        exclude = ["id", "user"]
        read_only_fields = ["updated_at"]
        extra_kwargs = {"income": {"min_value": 1, "error_messages": {"min_value": "Enter your income before tax."}}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():  # send amounts as numbers, not strings
            if isinstance(field, serializers.DecimalField):
                field.coerce_to_string = False


class AccountSerializer(serializers.ModelSerializer):
    monthly_fee = serializers.FloatField()

    class Meta:
        model = AccountOption
        fields = ["slug", "bank", "name", "min_annual_income", "max_annual_income", "monthly_fee", "needs_credit_card", "includes_lounge", "criteria", "note"]


class ResultSerializer(serializers.ModelSerializer):
    slug = serializers.CharField(source="account_id")
    net = serializers.FloatField()
    monthly_fee = serializers.FloatField()
    transaction_charges = serializers.FloatField()
    rewards = serializers.FloatField()
    interest = serializers.FloatField()

    class Meta:
        model = QualifyingOption
        fields = ["slug", "rank", "net", "monthly_fee", "transaction_charges", "rewards", "interest", "reward_items", "rewards_left_out", "calculated_at"]

from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken

from app.models import Grade

from .models import Agent, AgentRedemption, Device, User
from .utils import normalize_phone_number


class TokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()
    access = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    grade = serializers.SerializerMethodField()
    grade_id = serializers.PrimaryKeyRelatedField(
        queryset=Grade.objects.all(), write_only=True, required=False
    )

    def get_grade(self, obj):
        grade = obj.grades.first()
        return {"id": grade.id, "name": grade.name}

    class Meta:
        model = User
        exclude = [
            "is_active",
            "user_permissions",
            "groups",
            "email",
            "is_superuser",
            "is_staff",
            "password",
            "last_login",
        ]

    def update(self, instance, validated_data):
        instance.first_name = validated_data.get("first_name", instance.first_name)
        instance.last_name = validated_data.get("last_name", instance.last_name)
        instance.grades.set([validated_data.get("grade_id", instance.grades.first())])
        instance.profile_pic = validated_data.get("profile_pic", instance.profile_pic)
        instance.save()
        return instance


class LoginSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15, write_only=True)
    password = serializers.CharField(write_only=True)
    tokens = TokenSerializer(read_only=True)
    user = UserSerializer(read_only=True)

    def create(self, validated_data):
        phone_number = validated_data.get("phone_number")
        phone_number = normalize_phone_number(phone_number)
        password = validated_data.get("password")
        user = authenticate(phone_number=phone_number, password=password)
        if user:
            refresh = RefreshToken.for_user(user)
            access = refresh.access_token
            return {
                "user": user,
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(access),
                },
            }
        raise serializers.ValidationError(
            {"detail": "Invalid phone number or password"}
        )


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    tokens = TokenSerializer(read_only=True)
    gradeId = serializers.PrimaryKeyRelatedField(
        queryset=Grade.objects.all(), write_only=True, required=True
    )
    agent_id = serializers.IntegerField(
        write_only=True, required=False, allow_null=True
    )

    class GradeSerializer(serializers.ModelSerializer):
        class Meta:
            model = Grade
            fields = ["id", "name"]

    grade = serializers.SerializerMethodField()

    class Meta:
        model = User
        exclude = [
            "is_active",
            "user_permissions",
            "groups",
            "email",
            "is_superuser",
            "is_staff",
            "profile_pic",
            "last_login",
        ]

        read_only_fields = ["date_joined"]

    def get_grade(self, obj):
        grade = obj.grades.first()
        return {"id": grade.id, "name": grade.name}

    def validate_agent_id(self, value):
        if value is not None:
            try:
                agent = Agent.objects.get(id=value, is_approved=True)
            except Agent.DoesNotExist:
                raise serializers.ValidationError("Invalid or unapproved agent ID.")
        return value

    def create(self, validated_data):
        grade = validated_data.pop("gradeId")
        agent_id = validated_data.pop("agent_id", None)

        user = super().create(validated_data)
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        user.tokens = {
            "refresh": str(refresh),
            "access": str(access),
        }
        user.grades.set([grade])

        # Set registered_by if agent_id is provided
        if agent_id:
            try:
                agent = Agent.objects.get(id=agent_id, is_approved=True)
                user.registered_by = agent.user
                user.save()
            except Agent.DoesNotExist:
                pass  # Agent validation already handled in validate_agent_id

        return user


class DeviceSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Device
        exclude = []
        read_only_fields = ["id", "user"]

    def create(self, validated_data):
        device_id = validated_data.get("device_id")

        device, created = Device.objects.update_or_create(
            device_id=device_id, defaults=validated_data
        )
        return device


class AgentApplicationSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Agent
        fields = [
            "id_document",
            "bank_name",
            "bank_account_number",
            "account_name",
            "user",
        ]
        read_only_fields = [
            "id",
            "user",
            "coins",
            "is_approved",
            "approved_at",
            "rejected_at",
            "rejected_reason",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        user = self.context["request"].user
        if Agent.objects.filter(user=user).exists():
            raise serializers.ValidationError(
                "You have already applied to be an agent."
            )
        return attrs


class AgentStatusSerializer(serializers.ModelSerializer):
    user_phone = serializers.CharField(source="user.phone_number", read_only=True)
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = Agent
        fields = [
            "id",
            "user_phone",
            "user_name",
            "coins",
            "earnings",
            "is_approved",
            "approved_at",
            "rejected_at",
            "rejected_reason",
            "bank_name",
            "bank_account_number",
            "account_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user_phone",
            "user_name",
            "coins",
            "earnings",
            "is_approved",
            "approved_at",
            "rejected_at",
            "rejected_reason",
            "bank_name",
            "bank_account_number",
            "account_name",
            "created_at",
            "updated_at",
        ]

    def get_user_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name or ''}".strip()


class AgentRedemptionSerializer(serializers.ModelSerializer):
    agent_phone = serializers.CharField(
        source="agent.user.phone_number", read_only=True
    )
    agent_name = serializers.SerializerMethodField()
    processed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AgentRedemption
        fields = [
            "id",
            "agent",
            "agent_phone",
            "agent_name",
            "coins_redeemed",
            "birr_amount",
            "status",
            "notes",
            "processed_by",
            "processed_by_name",
            "processed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "agent_phone",
            "agent_name",
            "processed_by_name",
            "processed_at",
            "created_at",
            "updated_at",
        ]

    def get_agent_name(self, obj):
        return f"{obj.agent.user.first_name} {obj.agent.user.last_name or ''}".strip()

    def get_processed_by_name(self, obj):
        if obj.processed_by:
            return f"{obj.processed_by.first_name} {obj.processed_by.last_name or ''}".strip()
        return None

from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from rest_framework.exceptions import ValidationError
from .utils import normalize_phone_number
from .models import Device, User


class TokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()
    access = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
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
        ]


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
        raise serializers.ValidationError("Invalid phone number or password")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    tokens = TokenSerializer(read_only=True)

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
        ]

        read_only_fields = ["date_joined"]

    def create(self, validated_data):
        user = super().create(validated_data)

        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        user.tokens = {
            "refresh": str(refresh),
            "access": str(access),
        }

        return user


class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ["id", "device_id"]

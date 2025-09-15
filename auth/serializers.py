from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from rest_framework.exceptions import ValidationError
from .utils import normalize_phone_number
from .models import Device, User
from app.models import Grade


class TokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()
    access = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    grade = serializers.SerializerMethodField()
    grade_id=serializers.PrimaryKeyRelatedField(queryset=Grade.objects.all(),write_only=True,required=False)
    
    def get_grade(self, obj):
        grade = obj.grades.first()
        return {
            "id": grade.id,
            "name": grade.name
        }
    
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
        print(instance.grades.all())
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
        raise serializers.ValidationError({'detail':"Invalid phone number or password"})


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    tokens = TokenSerializer(read_only=True)
    gradeId = serializers.PrimaryKeyRelatedField(queryset=Grade.objects.all(),write_only=True,required=True)
    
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
            'last_login',
        ]

        read_only_fields = ["date_joined"]

    def get_grade(self, obj):
        grade = obj.grades.first()
        return {
            "id": grade.id,
            "name": grade.name
        }
    def create(self, validated_data):
        
        grade = validated_data.pop("gradeId")
        
        user = super().create(validated_data)
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        user.tokens = {
            "refresh": str(refresh),
            "access": str(access),
        }
        user.grades.set([grade])

        return user


class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ["id", "device_id"]

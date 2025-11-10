from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    def create(self, **kwargs):
        user = super().create(**kwargs)

        password = kwargs.get("password")
        if password:
            user.set_password(password)
            user.save()
        return user

    def create_user(
        self,
        phone_number,
        first_name,
        password,
        last_name=None,
        is_active=True,
        is_superuser=False,
        is_staff=False,
    ):
        user = self.model(
            phone_number=phone_number,
            first_name=first_name,
            last_name=last_name,
            is_active=is_active,
            is_superuser=is_superuser,
            is_staff=is_staff,
        )
        user.set_password(password)

        user.save()
        return user

    def create_superuser(self, phone_number, first_name, password, last_name=None):
        return self.create_user(
            phone_number,
            first_name,
            password,
            last_name,
            is_superuser=True,
            is_staff=True,
        )


class User(AbstractUser):
    def upload_to(self, filename):
        return filename

    profile_pic = models.ImageField(
        upload_to=upload_to,
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(
                [
                    "jpg",
                    "png",
                    "jpeg",
                    "heic",
                ]
            )
        ],
    )
    phone_number = models.CharField(
        max_length=255,
        unique=True,
        validators=[
            RegexValidator(regex=r"^(7|9)\d{8}$"),
        ],
    )
    last_name = models.CharField(max_length=255, blank=True, null=True)
    USERNAME_FIELD = "phone_number"
    username = None
    is_phone_verified = models.BooleanField(default=False)

    objects = UserManager()

    REQUIRED_FIELDS = ["first_name"]

    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Device(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    device_id = models.CharField(max_length=255)
    name = models.CharField(max_length=255, default="unknown")
    os = models.CharField(max_length=255, default="unknown")
    model = models.CharField(max_length=255, default="unknown")
    manufacturer = models.CharField(max_length=255, default="unknown")
    brand = models.CharField(max_length=255, default="unknown")

    def __str__(self):
        return f"{self.user.phone_number} - {self.name} ({self.os})"

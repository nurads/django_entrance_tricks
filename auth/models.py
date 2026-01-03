import secrets
import string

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


class Agent(models.Model):
    def upload_to(self, filename):
        return f"user_documents/{filename}"

    @staticmethod
    def generate_referral_code():
        """Generate a unique 5-character alphanumeric referral code."""
        alphabet = string.ascii_uppercase + string.digits
        while True:
            code = "".join(secrets.choice(alphabet) for _ in range(5))
            # Check case-insensitive uniqueness
            if not Agent.objects.filter(referral_code__iexact=code).exists():
                return code

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="agent")
    id_document = models.ImageField(upload_to=upload_to)
    coins = models.IntegerField(default=0)
    earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(null=True, blank=True)
    bank_name = models.CharField(max_length=255, null=True, blank=True)
    bank_account_number = models.CharField(max_length=255, null=True, blank=True)
    account_name = models.CharField(max_length=255, null=True, blank=True)
    referral_code = models.CharField(
        max_length=5,
        unique=True,
        null=True,
        blank=True,
        help_text="Unique 5-character alphanumeric referral code (case-insensitive)",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = self.generate_referral_code()
        # Ensure referral code is stored in uppercase for consistency
        if self.referral_code:
            self.referral_code = self.referral_code.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.phone_number} - {self.id_document}"


class AgentRedemption(models.Model):
    agent = models.ForeignKey(
        Agent, on_delete=models.CASCADE, related_name="redemptions"
    )
    coins_redeemed = models.IntegerField()
    birr_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="pending",
    )
    notes = models.TextField(null=True, blank=True)
    processed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_redemptions",
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.agent.user.phone_number} - {self.coins_redeemed} coins -> {self.birr_amount} BIRR"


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

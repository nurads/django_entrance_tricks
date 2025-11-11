import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

User = get_user_model()

# Create your models here.


class SystemMessage(models.Model):
    MESSAGE_TYPE_CHOICES = [
        ("start", "Welcome/Start Message"),
        ("help", "Help Message"),
        ("about_us", "About Us Message"),
        ("contact_us", "Contact Us Message"),
        ("payment_info", "Payment Information"),
        ("registration_success", "Registration Success Message"),
        ("registration_failed", "Registration Failed Message"),
        ("class_info", "Class Information"),
        ("subject_info", "Subject Information"),
        ("terms_conditions", "Terms and Conditions"),
        ("privacy_policy", "Privacy Policy"),
        ("maintenance", "Maintenance Message"),
        ("custom", "Custom Message"),
    ]

    message_type = models.CharField(
        max_length=50,
        choices=MESSAGE_TYPE_CHOICES,
        unique=True,
        help_text="Type of message",
    )
    title = models.CharField(max_length=200, help_text="Title of the message")
    content = models.TextField(help_text="Message content (HTML supported)")
    is_active = models.BooleanField(default=True)
    show_in_menu = models.BooleanField(
        default=False, help_text="Show this message as a menu option"
    )
    order = models.IntegerField(
        default=0, help_text="Display order (lower numbers first)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "System Message"
        verbose_name_plural = "System Messages"
        ordering = ["order", "message_type"]

    def __str__(self):
        return f"{self.get_message_type_display()}: {self.title}"

    @staticmethod
    def get_message(message_type):
        try:
            return SystemMessage.objects.get(
                message_type=message_type, is_active=True
            ).content
        except SystemMessage.DoesNotExist:
            return f"Message for {message_type} not found"

    @staticmethod
    def get_message_object(message_type):
        try:
            return SystemMessage.objects.get(message_type=message_type, is_active=True)
        except SystemMessage.DoesNotExist:
            return None


class Channel(models.Model):
    name = models.CharField(max_length=100, help_text="Channel name")
    chat_id = models.BigIntegerField(help_text="Telegram channel chat ID")
    invite_link = models.URLField(help_text="Telegram channel invite link")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Channel"
        verbose_name_plural = "Channels"

    def __str__(self):
        return f"{self.name} ({self.chat_id})"


class PackageChannel(models.Model):
    """Many-to-many relationship between Package and Channel with additional fields"""

    package = models.ForeignKey(
        "app.Package", on_delete=models.CASCADE, related_name="package_channels"
    )
    channel = models.ForeignKey(
        Channel, on_delete=models.CASCADE, related_name="package_channels"
    )
    is_primary = models.BooleanField(
        default=False, help_text="Is this the primary channel for the package?"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Channel for Package"
        verbose_name_plural = "Channels for Packages"
        unique_together = ["package", "channel"]

    def __str__(self):
        return f"{self.package.name} - {self.channel.name}"


# Create your models here.
class Contact(models.Model):
    # Define stream choices to match the Class model
    STREAM_CHOICES = [
        ("natural", "Natural"),
        ("social", "Social"),
        ("general", "General"),
    ]

    tg_id = models.BigIntegerField()
    chat_id = models.BigIntegerField()
    phone_number = models.CharField(max_length=255, null=True)
    username = models.CharField(max_length=255, null=True, blank=True)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255, null=True, blank=True)
    grade = models.ForeignKey(
        "app.Grade", on_delete=models.CASCADE, related_name="contacts"
    )
    is_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Student"
        verbose_name_plural = "Students"

    def __str__(self) -> str:
        return f"{self.first_name}:{self.tg_id}"


class PasswordResetToken(models.Model):
    """Model to store password reset tokens for Telegram bot"""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Password Reset Token"
        verbose_name_plural = "Password Reset Tokens"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Reset token for {self.user.phone_number}"

    @staticmethod
    def generate_token(user):
        """Generate a new password reset token for a user"""
        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(hours=24)
        return PasswordResetToken.objects.create(
            user=user, token=token, expires_at=expires_at
        )

    def is_valid(self):
        """Check if token is valid (not used and not expired)"""
        return not self.is_used and timezone.now() < self.expires_at


class BotUserSession(models.Model):
    """Store temporary user session data during registration and other flows"""

    tg_id = models.BigIntegerField(unique=True)
    chat_id = models.BigIntegerField()
    current_step = models.CharField(max_length=50, null=True, blank=True)
    registration_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Bot User Session"
        verbose_name_plural = "Bot User Sessions"

    def __str__(self):
        return f"Session for {self.tg_id}"

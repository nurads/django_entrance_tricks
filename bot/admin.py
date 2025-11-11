from django.contrib import admin

from .models import (
    BotUserSession,
    Channel,
    Contact,
    PackageChannel,
    PasswordResetToken,
    SystemMessage,
)


@admin.register(SystemMessage)
class SystemMessageAdmin(admin.ModelAdmin):
    list_display = (
        "message_type",
        "title",
        "is_active",
        "show_in_menu",
        "order",
        "created_at",
    )
    list_filter = ("is_active", "show_in_menu", "message_type")
    search_fields = ("title", "content", "message_type")
    ordering = ("order", "message_type")


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ("name", "chat_id", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "chat_id", "description")


@admin.register(PackageChannel)
class PackageChannelAdmin(admin.ModelAdmin):
    list_display = ("package", "channel", "is_primary", "created_at")
    list_filter = ("is_primary", "created_at")
    search_fields = ("package__name", "channel__name")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "phone_number",
        "grade",
        "is_admin",
        "created_at",
    )
    list_filter = ("is_admin", "grade", "created_at")
    search_fields = ("first_name", "last_name", "phone_number", "username", "tg_id")
    readonly_fields = ("created_at", "updated_at")


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "token", "is_used", "created_at", "expires_at")
    list_filter = ("is_used", "created_at", "expires_at")
    search_fields = ("user__phone_number", "user__first_name", "token")
    readonly_fields = ("token", "created_at", "expires_at")
    ordering = ("-created_at",)


@admin.register(BotUserSession)
class BotUserSessionAdmin(admin.ModelAdmin):
    list_display = ("tg_id", "chat_id", "current_step", "created_at", "updated_at")
    list_filter = ("current_step", "created_at")
    search_fields = ("tg_id", "chat_id")
    readonly_fields = ("created_at", "updated_at")

from decimal import Decimal

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from django.utils.html import format_html

from .models import Agent, AgentRedemption, Device, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "phone_number",
        "first_name",
        "last_name",
        "email",
        "is_active",
        "is_staff",
        "date_joined",
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "date_joined")
    search_fields = ("phone_number", "first_name", "last_name", "email")
    ordering = ("-date_joined",)
    actions = ["activate_users", "deactivate_users", "make_staff", "remove_staff"]

    fieldsets = (
        (None, {"fields": ("phone_number", "password")}),
        (
            "Personal info",
            {"fields": ("first_name", "last_name", "email", "profile_pic")},
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "phone_number",
                    "first_name",
                    "last_name",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    readonly_fields = ("date_joined", "last_login")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related()

    def activate_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} users were successfully activated.")

    activate_users.short_description = "Activate selected users"

    def deactivate_users(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} users were successfully deactivated.")

    deactivate_users.short_description = "Deactivate selected users"

    def make_staff(self, request, queryset):
        updated = queryset.update(is_staff=True)
        self.message_user(request, f"{updated} users were granted staff privileges.")

    make_staff.short_description = "Grant staff privileges to selected users"

    def remove_staff(self, request, queryset):
        updated = queryset.update(is_staff=False)
        self.message_user(request, f"{updated} users had staff privileges removed.")

    remove_staff.short_description = "Remove staff privileges from selected users"


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("user_phone", "name", "os", "device_id")
    list_filter = ("os",)
    search_fields = ("user__phone_number", "name", "device_id")
    readonly_fields = ("device_id",)

    def user_phone(self, obj):
        return obj.user.phone_number

    user_phone.short_description = "User Phone"
    user_phone.admin_order_field = "user__phone_number"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = (
        "id_document_preview",
        "user_info",
        "coins_display",
        "earnings_display",
        "status_badge",
        "bank_info_summary",
        "created_at_formatted",
    )
    list_filter = ("is_approved", "created_at", "bank_name")
    search_fields = (
        "user__phone_number",
        "user__first_name",
        "user__last_name",
        "bank_name",
        "account_name",
        "referral_code",
    )
    readonly_fields = (
        "coins",
        "earnings",
        "referral_code",
        "created_at",
        "updated_at",
        "approved_at",
        "rejected_at",
        "id_document_display",
        "status_summary",
    )
    actions = [
        "approve_agents",
        "reject_agents",
        "reset_approval_status",
        "add_coins",
        "deduct_coins",
    ]
    list_per_page = 25
    date_hierarchy = "created_at"

    fieldsets = (
        (
            "User Information",
            {
                "fields": ("user",),
                "classes": ("wide",),
            },
        ),
        (
            "Application Document",
            {
                "fields": ("id_document", "id_document_display"),
                "classes": ("wide",),
            },
        ),
        (
            "Status",
            {
                "fields": (
                    "is_approved",
                    "status_summary",
                    "approved_at",
                    "rejected_at",
                    "rejected_reason",
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Coins & Rewards",
            {
                "fields": ("coins", "earnings"),
                "classes": ("wide",),
            },
        ),
        (
            "Bank Information",
            {
                "fields": ("bank_name", "bank_account_number", "account_name"),
                "classes": ("wide",),
            },
        ),
        (
            "Referral Code",
            {
                "fields": ("referral_code",),
                "classes": ("wide",),
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    def id_document_preview(self, obj):
        """Display ID document as thumbnail"""
        if obj.id_document:
            return format_html(
                '<a href="{}" target="_blank">'
                '<img src="{}" style="max-width: 60px; max-height: 60px; border-radius: 4px; border: 1px solid #ddd;" />'
                "</a>",
                obj.id_document.url,
                obj.id_document.url,
            )
        return format_html('<span style="color: #999;">No document</span>')

    id_document_preview.short_description = "ID Document"
    id_document_preview.admin_order_field = "id_document"

    def id_document_display(self, obj):
        """Display ID document in detail view"""
        if obj.id_document:
            return format_html(
                '<a href="{}" target="_blank">'
                '<img src="{}" style="max-width: 400px; max-height: 400px; border-radius: 8px; border: 2px solid #ddd; box-shadow: 0 2px 8px rgba(0,0,0,0.1);" />'
                '</a><br><br><a href="{}" target="_blank" style="color: #417690; text-decoration: none;">📄 View Full Size</a>',
                obj.id_document.url,
                obj.id_document.url,
                obj.id_document.url,
            )
        return format_html('<span style="color: #999;">No document uploaded</span>')

    id_document_display.short_description = "ID Document Preview"

    def user_info(self, obj):
        """Display user information with styling"""
        name = f"{obj.user.first_name} {obj.user.last_name or ''}".strip()
        phone = obj.user.phone_number
        email = obj.user.email or "No email"

        return format_html(
            '<div style="line-height: 1.6;">'
            '<strong style="font-size: 14px; color: #333;">{}</strong><br>'
            '<span style="color: #666;">📱 {}</span><br>'
            '<span style="color: #999; font-size: 12px;">✉️ {}</span>'
            "</div>",
            name,
            phone,
            email,
        )

    user_info.short_description = "User Information"
    user_info.admin_order_field = "user__first_name"

    def coins_display(self, obj):
        """Display coins with icon and color coding"""
        coins = obj.coins
        coins_formatted = f"{coins:,}"  # Format with commas
        if coins >= 1000:
            color = "#28a745"  # Green for high coins
            icon = "💰"
        elif coins >= 500:
            color = "#ffc107"  # Yellow for medium coins
            icon = "💵"
        else:
            color = "#dc3545"  # Red for low coins
            icon = "💸"

        return format_html(
            '<div style="text-align: center;">'
            '<span style="font-size: 18px;">{}</span>'
            '<strong style="font-size: 16px; color: {}; margin-left: 5px;">{}</strong>'
            "</div>",
            icon,
            color,
            coins_formatted,
        )

    coins_display.short_description = "Coins"
    coins_display.admin_order_field = "coins"

    def earnings_display(self, obj):
        """Display earnings with icon and color coding"""
        earnings = obj.earnings
        earnings_formatted = (
            f"{earnings:,.2f}"  # Format with commas and 2 decimal places
        )
        if earnings >= 1000:
            color = "#28a745"  # Green for high earnings
            icon = "💵"
        elif earnings >= 500:
            color = "#ffc107"  # Yellow for medium earnings
            icon = "💰"
        else:
            color = "#6c757d"  # Gray for low earnings
            icon = "💸"

        return format_html(
            '<div style="text-align: center;">'
            '<span style="font-size: 18px;">{}</span>'
            '<strong style="font-size: 16px; color: {}; margin-left: 5px;">{} BIRR</strong>'
            "</div>",
            icon,
            color,
            earnings_formatted,
        )

    earnings_display.short_description = "Earnings"
    earnings_display.admin_order_field = "earnings"

    def status_badge(self, obj):
        """Display approval status with colored badge"""
        if obj.is_approved:
            badge_color = "#28a745"
            bg_color = "#d4edda"
            text = "✓ Approved"
            icon = "✅"
        elif obj.rejected_at:
            badge_color = "#dc3545"
            bg_color = "#f8d7da"
            text = "✗ Rejected"
            icon = "❌"
        else:
            badge_color = "#ffc107"
            bg_color = "#fff3cd"
            text = "⏳ Pending"
            icon = "⏳"

        return format_html(
            '<span style="'
            "display: inline-block; "
            "padding: 4px 12px; "
            "border-radius: 12px; "
            "background-color: {}; "
            "color: {}; "
            "font-weight: 600; "
            "font-size: 12px; "
            "border: 1px solid {};"
            '">{} {}</span>',
            bg_color,
            badge_color,
            badge_color,
            icon,
            text,
        )

    status_badge.short_description = "Status"
    status_badge.admin_order_field = "is_approved"

    def status_summary(self, obj):
        """Display detailed status summary in detail view"""
        status_html = []

        if obj.is_approved:
            status_html.append(
                format_html(
                    '<div style="padding: 10px; background-color: #d4edda; border-left: 4px solid #28a745; margin-bottom: 10px; border-radius: 4px;">'
                    '<strong style="color: #28a745;">✅ Approved</strong><br>'
                    '<span style="color: #666; font-size: 12px;">Approved on: {}</span>'
                    "</div>",
                    (
                        obj.approved_at.strftime("%B %d, %Y at %I:%M %p")
                        if obj.approved_at
                        else "N/A"
                    ),
                )
            )
        elif obj.rejected_at:
            status_html.append(
                format_html(
                    '<div style="padding: 10px; background-color: #f8d7da; border-left: 4px solid #dc3545; margin-bottom: 10px; border-radius: 4px;">'
                    '<strong style="color: #dc3545;">❌ Rejected</strong><br>'
                    '<span style="color: #666; font-size: 12px;">Rejected on: {}</span><br>'
                    '<span style="color: #666; font-size: 12px;">Reason: {}</span>'
                    "</div>",
                    (
                        obj.rejected_at.strftime("%B %d, %Y at %I:%M %p")
                        if obj.rejected_at
                        else "N/A"
                    ),
                    obj.rejected_reason or "No reason provided",
                )
            )
        else:
            status_html.append(
                format_html(
                    '<div style="padding: 10px; background-color: #fff3cd; border-left: 4px solid #ffc107; margin-bottom: 10px; border-radius: 4px;">'
                    '<strong style="color: #856404;">⏳ Pending Review</strong><br>'
                    '<span style="color: #666; font-size: 12px;">Application submitted on: {}</span>'
                    "</div>",
                    obj.created_at.strftime("%B %d, %Y at %I:%M %p"),
                )
            )

        return format_html("".join(status_html))

    status_summary.short_description = "Status Summary"

    def bank_info_summary(self, obj):
        """Display bank information summary"""
        if obj.bank_name:
            return format_html(
                '<div style="line-height: 1.5;">'
                '<span style="color: #666; font-size: 12px;">🏦 {}</span><br>'
                '<span style="color: #999; font-size: 11px;">Account: {}</span>'
                "</div>",
                obj.bank_name,
                obj.account_name or "N/A",
            )
        return format_html(
            '<span style="color: #999; font-size: 12px;">No bank info</span>'
        )

    bank_info_summary.short_description = "Bank Info"
    bank_info_summary.admin_order_field = "bank_name"

    def created_at_formatted(self, obj):
        """Display formatted creation date"""
        return format_html(
            '<div style="line-height: 1.5;">'
            '<span style="color: #666; font-size: 12px;">📅 {}</span><br>'
            '<span style="color: #999; font-size: 11px;">{}</span>'
            "</div>",
            obj.created_at.strftime("%b %d, %Y"),
            obj.created_at.strftime("%I:%M %p"),
        )

    created_at_formatted.short_description = "Created"
    created_at_formatted.admin_order_field = "created_at"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")

    class Media:
        css = {"all": ("admin/css/agent_admin.css",)}

    empty_value_display = "—"

    def get_list_display_links(self, request, list_display):
        """Make user_info clickable"""
        return ["user_info"]

    def approve_agents(self, request, queryset):
        """Approve selected agents"""
        now = timezone.now()
        updated = 0
        for agent in queryset:
            if not agent.is_approved:
                agent.is_approved = True
                agent.approved_at = now
                agent.rejected_at = None
                agent.rejected_reason = None
                agent.save()
                updated += 1
        self.message_user(
            request,
            f"{updated} agent(s) were successfully approved.",
        )

    approve_agents.short_description = "Approve selected agents"

    def reject_agents(self, request, queryset):
        """Reject selected agents"""
        now = timezone.now()
        updated = 0
        for agent in queryset:
            agent.is_approved = False
            agent.rejected_at = now
            agent.approved_at = None
            if not agent.rejected_reason:
                agent.rejected_reason = "Bulk rejection from admin"
            agent.save()
            updated += 1
        self.message_user(
            request,
            f"{updated} agent(s) were successfully rejected.",
        )

    reject_agents.short_description = "Reject selected agents"

    def reset_approval_status(self, request, queryset):
        """Reset approval status for selected agents"""
        updated = 0
        for agent in queryset:
            agent.is_approved = False
            agent.approved_at = None
            agent.rejected_at = None
            agent.rejected_reason = None
            agent.save()
            updated += 1
        self.message_user(
            request,
            f"{updated} agent(s) had their approval status reset.",
        )

    reset_approval_status.short_description = (
        "Reset approval status for selected agents"
    )

    def add_coins(self, request, queryset):
        """Add coins to selected agents"""
        updated = 0
        for agent in queryset:
            # You can customize the amount here or make it configurable
            coins_to_add = 100  # Default amount, can be made configurable
            agent.coins += coins_to_add
            agent.save()
            updated += 1
        self.message_user(
            request,
            f"{coins_to_add} coins were added to {updated} agent(s).",
        )

    add_coins.short_description = "Add 100 coins to selected agents"

    def deduct_coins(self, request, queryset):
        """Deduct coins from selected agents"""
        updated = 0
        for agent in queryset:
            # You can customize the amount here or make it configurable
            coins_to_deduct = 100  # Default amount, can be made configurable
            if agent.coins >= coins_to_deduct:
                agent.coins -= coins_to_deduct
                agent.save()
                updated += 1
        self.message_user(
            request,
            f"{coins_to_deduct} coins were deducted from {updated} agent(s).",
        )

    deduct_coins.short_description = "Deduct 100 coins from selected agents"


@admin.register(AgentRedemption)
class AgentRedemptionAdmin(admin.ModelAdmin):
    list_display = (
        "agent_phone",
        "agent_name",
        "coins_redeemed",
        "birr_amount",
        "status",
        "processed_by_name",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "agent__user__phone_number",
        "agent__user__first_name",
        "agent__user__last_name",
    )
    readonly_fields = ("created_at", "updated_at", "processed_at")
    actions = ["approve_redemptions", "reject_redemptions", "reset_redemption_status"]
    fieldsets = (
        ("Agent", {"fields": ("agent",)}),
        ("Redemption Details", {"fields": ("coins_redeemed", "birr_amount", "status")}),
        ("Processing", {"fields": ("processed_by", "processed_at", "notes")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    def agent_phone(self, obj):
        return obj.agent.user.phone_number

    agent_phone.short_description = "Agent Phone"
    agent_phone.admin_order_field = "agent__user__phone_number"

    def agent_name(self, obj):
        return f"{obj.agent.user.first_name} {obj.agent.user.last_name or ''}".strip()

    agent_name.short_description = "Agent Name"
    agent_name.admin_order_field = "agent__user__first_name"

    def processed_by_name(self, obj):
        if obj.processed_by:
            return f"{obj.processed_by.first_name} {obj.processed_by.last_name or ''}".strip()
        return "-"

    processed_by_name.short_description = "Processed By"
    processed_by_name.admin_order_field = "processed_by__first_name"

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("agent", "agent__user", "processed_by")
        )

    def approve_redemptions(self, request, queryset):
        """Approve selected redemptions"""
        now = timezone.now()
        updated = 0
        for redemption in queryset:
            if redemption.status != "approved":
                # Add birr_amount to agent earnings
                agent = redemption.agent
                agent.earnings += redemption.birr_amount
                agent.save()

                redemption.status = "approved"
                redemption.processed_by = request.user
                redemption.processed_at = now
                redemption.save()
                updated += 1
        self.message_user(
            request,
            f"{updated} redemption(s) were successfully approved.",
        )

    approve_redemptions.short_description = "Approve selected redemptions"

    def reject_redemptions(self, request, queryset):
        """Reject selected redemptions"""
        now = timezone.now()
        updated = 0
        for redemption in queryset:
            if redemption.status != "rejected":
                # If it was already approved, deduct earnings
                if redemption.status == "approved":
                    agent = redemption.agent
                    agent.earnings -= redemption.birr_amount
                    if agent.earnings < 0:
                        agent.earnings = Decimal("0.00")
                    agent.save()

                # Return coins to agent if not already returned
                if redemption.status == "pending":
                    agent = redemption.agent
                    agent.coins += redemption.coins_redeemed
                    agent.save()

                redemption.status = "rejected"
                redemption.processed_by = request.user
                redemption.processed_at = now
                if not redemption.notes:
                    redemption.notes = "Bulk rejection from admin"
                redemption.save()
                updated += 1
        self.message_user(
            request,
            f"{updated} redemption(s) were successfully rejected.",
        )

    reject_redemptions.short_description = "Reject selected redemptions"

    def reset_redemption_status(self, request, queryset):
        """Reset status to pending for selected redemptions"""
        updated = 0
        for redemption in queryset:
            # If it was approved, deduct earnings
            if redemption.status == "approved":
                agent = redemption.agent
                agent.earnings -= redemption.birr_amount
                if agent.earnings < 0:
                    agent.earnings = Decimal("0.00")
                agent.save()

            # Return coins if it was rejected
            if redemption.status == "rejected":
                agent = redemption.agent
                agent.coins += redemption.coins_redeemed
                agent.save()

            redemption.status = "pending"
            redemption.processed_by = None
            redemption.processed_at = None
            redemption.save()
            updated += 1
        self.message_user(
            request,
            f"{updated} redemption(s) had their status reset to pending.",
        )

    reset_redemption_status.short_description = (
        "Reset status to pending for selected redemptions"
    )

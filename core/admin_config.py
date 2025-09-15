"""
Admin configuration for Django Entrance Tricks
This file contains additional admin configurations and utilities
"""

from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe


class BaseAdminMixin:
    """Base mixin for common admin functionality"""

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        qs = super().get_queryset(request)
        # Add select_related for common foreign keys
        if hasattr(self.model, "_meta"):
            related_fields = [
                f.name
                for f in self.model._meta.get_fields()
                if f.many_to_one and f.related_model
            ]
            if related_fields:
                qs = qs.select_related(
                    *related_fields[:3]
                )  # Limit to 3 to avoid too many joins
        return qs


def admin_display_with_link(field_name, link_field=None, link_text=None):
    """
    Decorator to create admin display methods with links
    Usage: @admin_display_with_link('user', 'user_id', 'View User')
    """

    def decorator(func):
        def wrapper(self, obj):
            value = getattr(obj, field_name)
            if value and link_field:
                link_url = reverse(
                    f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change",
                    args=[getattr(obj, link_field)],
                )
                return format_html('<a href="{}">{}</a>', link_url, value)
            return value

        wrapper.short_description = link_text or field_name.replace("_", " ").title()
        wrapper.admin_order_field = field_name
        return wrapper

    return decorator


class ReadOnlyAdminMixin:
    """Mixin to make admin read-only"""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ExportAdminMixin:
    """Mixin to add export functionality"""

    actions = ["export_selected"]

    def export_selected(self, request, queryset):
        """Export selected objects to CSV"""
        import csv

        from django.http import HttpResponse

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="{self.model._meta.verbose_name_plural}.csv"'
        )

        writer = csv.writer(response)

        # Write headers
        field_names = [field.name for field in self.model._meta.fields]
        writer.writerow(field_names)

        # Write data
        for obj in queryset:
            row = [getattr(obj, field) for field in field_names]
            writer.writerow(row)

        return response

    export_selected.short_description = "Export selected items to CSV"


# Admin site customization
admin.site.site_header = "Django Entrance Tricks Administration"
admin.site.site_title = "Django Entrance Tricks Admin"
admin.site.index_title = "Welcome to Django Entrance Tricks Administration"

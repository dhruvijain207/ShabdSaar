import csv

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.utils.html import format_html

from .models import ScanHistory


class UserAdmin(BaseUserAdmin):
    list_display = (
        "username",
        "first_name",
        "last_name",
        "is_active",
        "is_staff",
        "date_joined",
        "last_login",
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "date_joined")
    search_fields = ("username", "first_name", "last_name", "email")
    ordering = ("-date_joined",)
    actions = ("make_active", "make_inactive", "grant_staff_access", "remove_staff_access")

    @admin.action(description="Activate selected users")
    def make_active(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} user(s) activated.")

    @admin.action(description="Deactivate selected users")
    def make_inactive(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} user(s) deactivated.")

    @admin.action(description="Grant staff access to selected users")
    def grant_staff_access(self, request, queryset):
        updated = queryset.update(is_staff=True)
        self.message_user(request, f"Staff access granted for {updated} user(s).")

    @admin.action(description="Remove staff access from selected users")
    def remove_staff_access(self, request, queryset):
        updated = queryset.update(is_staff=False)
        self.message_user(request, f"Staff access removed for {updated} user(s).")


try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, UserAdmin)


@admin.register(ScanHistory)
class ScanHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "script",
        "confidence_display",
        "transliteration_status",
        "created_at",
    )
    list_filter = ("script", "created_at", "user")
    search_fields = ("user__username", "extracted_text", "transliteration")
    ordering = ("-created_at",)
    date_hierarchy = "created_at"
    list_select_related = ("user",)
    list_per_page = 25
    autocomplete_fields = ("user",)
    actions = ("mark_transliteration_pending", "export_selected_to_csv")

    readonly_fields = (
        "created_at",
        "image_preview",
        "short_extracted_text",
        "short_transliteration",
    )
    fields = (
        "user",
        "script",
        "confidence",
        "created_at",
        "image",
        "image_preview",
        "short_extracted_text",
        "short_transliteration",
    )

    def has_module_permission(self, request):
        return request.user.is_staff

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    @admin.display(description="Confidence")
    def confidence_display(self, obj):
        return f"{obj.confidence:.2f}%"

    @admin.display(description="Transliteration")
    def transliteration_status(self, obj):
        return "Available" if obj.transliteration else "Pending"

    @admin.display(description="Extracted Text")
    def short_extracted_text(self, obj):
        text = (obj.extracted_text or "").strip()
        if len(text) > 160:
            return f"{text[:160]}..."
        return text or "-"

    @admin.display(description="Transliteration Output")
    def short_transliteration(self, obj):
        text = (obj.transliteration or "").strip()
        if len(text) > 160:
            return f"{text[:160]}..."
        return text or "-"

    @admin.display(description="Image Preview")
    def image_preview(self, obj):
        if not obj.image:
            return "-"
        return format_html(
            '<a href="{0}" target="_blank">Open</a><br><img src="{0}" width="260" style="margin-top:8px;border-radius:8px;" />',
            obj.image.url,
        )

    @admin.action(description="Mark transliteration as pending")
    def mark_transliteration_pending(self, request, queryset):
        updated = queryset.update(transliteration=None)
        self.message_user(request, f"{updated} item(s) marked as pending.")

    @admin.action(description="Export selected rows to CSV")
    def export_selected_to_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=scan_history.csv"

        writer = csv.writer(response)
        writer.writerow(
            [
                "ID",
                "Username",
                "Script",
                "Confidence",
                "Extracted Text",
                "Transliteration",
                "Created At",
            ]
        )

        for item in queryset.select_related("user"):
            writer.writerow(
                [
                    item.id,
                    item.user.username,
                    item.script,
                    item.confidence,
                    (item.extracted_text or "").replace("\n", " ").strip(),
                    (item.transliteration or "").replace("\n", " ").strip(),
                    item.created_at.isoformat(),
                ]
            )

        return response


admin.site.site_header = "ShabdSaar Admin"
admin.site.site_title = "ShabdSaar Admin Portal"
admin.site.index_title = "Manage Users, OCR Scans and Transliterations"

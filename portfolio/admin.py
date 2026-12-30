from django.conf import settings
from django.contrib import admin, messages

from .models import ContactMessage, Profile, Project, ResumeEntry, Skill
from .notifications import notify_owner


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "technologies",
        "created_at",
    )
    search_fields = ("title", "description", "technologies")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "created_at", "notified_at")
    search_fields = ("name", "email", "subject")
    list_filter = ("created_at",)
    readonly_fields = ("created_at", "notified_at")
    actions = ["retry_notifications"]

    @admin.action(description="Send missing owner notifications", permissions=["change"])
    def retry_notifications(self, request, queryset):
        if not settings.CONTACT_NOTIFY_TO:
            self.message_user(request, "Email notifications are disabled.", messages.WARNING)
            return
        pending = queryset.filter(notified_at__isnull=True)
        count = pending.count()
        sent = sum(notify_owner(message) for message in pending)
        self.message_user(
            request,
            f"Sent {sent} of {count} pending notifications.",
            messages.SUCCESS if sent == count else messages.WARNING,
        )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "email")

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not Profile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "position")
    list_editable = ("position",)


@admin.register(ResumeEntry)
class ResumeEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "section", "period", "position")
    list_filter = ("section",)
    list_editable = ("position",)
    search_fields = ("title", "organization", "description")

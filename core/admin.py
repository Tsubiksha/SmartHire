"""SmartHire - Core Admin"""
from django.contrib import admin
from core.models import SiteSettings, ActivityLog, Notification


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ['platform_name', 'maintenance_mode', 'email_notifications_enabled']

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'description', 'ip_address', 'created_at']
    list_filter = ['action']
    search_fields = ['user__email', 'description']
    readonly_fields = ['user', 'action', 'description', 'metadata', 'ip_address', 'user_agent', 'created_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'type', 'title', 'is_read', 'created_at']
    list_filter = ['type', 'is_read']
    search_fields = ['recipient__email', 'title']

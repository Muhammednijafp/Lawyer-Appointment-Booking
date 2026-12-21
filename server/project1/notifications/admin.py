from django.contrib import admin
from .models import Notification, SupportMessage


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "notification_type", "is_read", "created_at"]
    list_filter = ["notification_type", "is_read"]
    search_fields = ["title", "user__username"]


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "email", "category", "subject", "status", "created_at"]
    list_filter = ["category", "status", "created_at"]
    search_fields = ["name", "email", "subject", "message"]

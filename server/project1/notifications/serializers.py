from rest_framework import serializers
from .models import Notification, SupportMessage


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "user",
            "title",
            "message",
            "notification_type",
            "is_read",
            "created_at",
        ]
        read_only_fields = ["user", "created_at"]


class SupportMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportMessage
        fields = [
            "id",
            "name",
            "email",
            "category",
            "subject",
            "message",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]

    def validate_name(self, value):
        cleaned = (value or "").strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Please enter your full name.")
        return cleaned

    def validate_subject(self, value):
        cleaned = (value or "").strip()
        if len(cleaned) < 4:
            raise serializers.ValidationError("Subject must be at least 4 characters.")
        return cleaned

    def validate_message(self, value):
        cleaned = (value or "").strip()
        if len(cleaned) < 10:
            raise serializers.ValidationError("Please provide at least 10 characters describing your message or complaint.")
        return cleaned

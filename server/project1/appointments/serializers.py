from django.utils import timezone
from rest_framework import serializers
from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    client_username = serializers.CharField(source="client.username", read_only=True)
    lawyer_username = serializers.CharField(source="lawyer.username", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "client", "client_username",
            "lawyer", "lawyer_username",
            "category", "category_name",
            "description",
            "appointment_date",
            "status",
            "created_at",
        ]
        read_only_fields = ["client", "status", "created_at"]

    def validate_lawyer(self, value):
        if value.role != "LAWYER":
            raise serializers.ValidationError("Selected user is not a registered lawyer.")
        return value

    def validate_appointment_date(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Appointment date must be in the future.")
        return value

    def validate(self, data):
        lawyer = data.get("lawyer")
        appointment_date = data.get("appointment_date")

        if lawyer and appointment_date:
            conflict_exists = Appointment.objects.filter(
                lawyer=lawyer,
                appointment_date=appointment_date,
                status__in=["Pending", "Approved"],
            ).exists()
            if conflict_exists:
                raise serializers.ValidationError({
                    "appointment_date": "This advocate already has a pending or approved consultation at this time."
                })

        return data

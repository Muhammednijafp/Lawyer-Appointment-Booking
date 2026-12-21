from django.conf import settings
from django.db import models


class Notification(models.Model):

    NOTIFICATION_TYPES = (
        ("APPOINTMENT", "Appointment"),
        ("INVOICE", "Invoice"),
        ("CASE", "Case"),
        ("SYSTEM", "System"),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES,
    )

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} → {self.user.username}"


class SupportMessage(models.Model):
    CATEGORY_CHOICES = (
        ("COMPLAINT", "Complaint"),
        ("FEEDBACK", "Feedback"),
        ("VERIFICATION_HELP", "Bar Verification Help"),
        ("TECHNICAL", "Technical Issue"),
        ("GENERAL", "General Inquiry"),
    )

    STATUS_CHOICES = (
        ("OPEN", "Open"),
        ("IN_REVIEW", "In Review"),
        ("RESOLVED", "Resolved"),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_messages",
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES, default="GENERAL")
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="OPEN")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[#LC-{self.id}] {self.category}: {self.subject}"

from django.conf import settings
from django.db import models


class Hearing(models.Model):
    STATUS_CHOICES = (
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Adjourned', 'Adjourned'),
        ('Cancelled', 'Cancelled'),
    )

    case = models.ForeignKey(
        'cases.Case',
        on_delete=models.CASCADE,
        related_name='hearings',
    )
    title = models.CharField(max_length=255)
    court_name = models.CharField(max_length=255)
    judge_name = models.CharField(max_length=150, blank=True, null=True)
    hearing_date = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Scheduled',
        db_index=True,
    )
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_hearings',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['hearing_date']

    def __str__(self):
        return f"{self.title} ({self.case.title}) - {self.status}"

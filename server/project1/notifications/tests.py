from django.core import mail
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from notifications.models import Notification, SupportMessage


class ContactSupportTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="sup_admin", email="admin@lawcore.legal", password="Password123!", role="ADMIN"
        )

    def test_public_complaint_creates_ticket_sends_email_and_notifies_admin(self):
        res = self.client.post(reverse("contact_support"), {
            "name": "Aarav Menon",
            "email": "aarav@example.com",
            "category": "COMPLAINT",
            "subject": "Appointment calendar delay",
            "message": "I had trouble updating my preferred consultation time slot.",
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("ticket_id", res.data)
        self.assertEqual(SupportMessage.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("LawCore #LC-", mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].reply_to, ["aarav@example.com"])
        self.assertTrue(Notification.objects.filter(user=self.admin).exists())

    def test_invalid_complaint_rejected(self):
        res = self.client.post(reverse("contact_support"), {
            "name": "A",
            "email": "invalid-email",
            "subject": "Hi",
            "message": "short",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

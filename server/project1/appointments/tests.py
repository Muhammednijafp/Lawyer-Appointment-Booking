from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User, LawyerProfile
from cases.models import Case, CaseCategory
from chat.models import ChatRoom


class AppointmentWorkflowTests(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="appt_client", email="c@test.com", password="Password123!", role="CLIENT"
        )
        self.lawyer_user = User.objects.create_user(
            username="appt_lawyer", email="l@test.com", password="Password123!", role="LAWYER"
        )
        LawyerProfile.objects.create(user=self.lawyer_user, bar_council_number="KL/100/2020")
        self.category = CaseCategory.objects.create(name="Civil")

    def test_appointment_approve_creates_case_and_prevents_double_booking(self):
        future_dt = (timezone.now() + timedelta(days=2)).replace(microsecond=0)
        self.client.force_authenticate(user=self.client_user)

        create_res = self.client.post("/api/appointments/", {
            "lawyer": self.lawyer_user.id,
            "category": self.category.id,
            "description": "Property partition dispute",
            "appointment_date": future_dt.isoformat(),
        })
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        appt_id = create_res.data["id"]

        # Conflict check for identical slot
        conflict_res = self.client.post("/api/appointments/", {
            "lawyer": self.lawyer_user.id,
            "category": self.category.id,
            "description": "Another request",
            "appointment_date": future_dt.isoformat(),
        })
        self.assertEqual(conflict_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Lawyer approves -> Case + ChatRoom created
        self.client.force_authenticate(user=self.lawyer_user)
        approve_res = self.client.post(f"/api/appointments/{appt_id}/approve/")
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        case_id = approve_res.data["case_id"]
        self.assertTrue(Case.objects.filter(id=case_id, status="Ongoing").exists())
        self.assertTrue(ChatRoom.objects.filter(case_id=case_id).exists())

    def test_past_appointment_rejected(self):
        past_dt = timezone.now() - timedelta(days=1)
        self.client.force_authenticate(user=self.client_user)
        res = self.client.post("/api/appointments/", {
            "lawyer": self.lawyer_user.id,
            "category": self.category.id,
            "description": "Past booking",
            "appointment_date": past_dt.isoformat(),
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

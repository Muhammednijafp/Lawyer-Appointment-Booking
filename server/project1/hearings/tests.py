from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from cases.models import Case, CaseCategory, CaseActivityLog
from hearings.models import Hearing


class HearingApiTests(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="h_client", email="hc@test.com", password="Password123!", role="CLIENT"
        )
        self.lawyer_user = User.objects.create_user(
            username="h_lawyer", email="hl@test.com", password="Password123!", role="LAWYER"
        )
        self.category = CaseCategory.objects.create(name="Criminal")
        self.case = Case.objects.create(
            title="Bail Application",
            description="Urgent bail matter",
            client=self.client_user,
            lawyer=self.lawyer_user,
            category=self.category,
            status="Ongoing",
        )

    def test_lawyer_can_schedule_hearing_and_client_can_view_only(self):
        hearing_dt = (timezone.now() + timedelta(days=5)).isoformat()

        # Client cannot create hearing
        self.client.force_authenticate(user=self.client_user)
        forbidden = self.client.post("/api/hearings/", {
            "case": self.case.id,
            "title": "First Hearing",
            "court_name": "High Court of Kerala",
            "hearing_date": hearing_dt,
        })
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Lawyer creates hearing
        self.client.force_authenticate(user=self.lawyer_user)
        created = self.client.post("/api/hearings/", {
            "case": self.case.id,
            "title": "First Hearing",
            "court_name": "High Court of Kerala",
            "judge_name": "Hon. Justice Nair",
            "hearing_date": hearing_dt,
        })
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Hearing.objects.count(), 1)
        self.assertTrue(
            CaseActivityLog.objects.filter(case=self.case, action_type="Hearing Scheduled").exists()
        )

        # Client can read their hearing
        self.client.force_authenticate(user=self.client_user)
        list_res = self.client.get("/api/hearings/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from cases.models import Case, CaseCategory
from billing.models import Invoice


class BillingTests(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="b_client", email="bc@test.com", password="Password123!", role="CLIENT"
        )
        self.lawyer_user = User.objects.create_user(
            username="b_lawyer", email="bl@test.com", password="Password123!", role="LAWYER"
        )
        self.category = CaseCategory.objects.create(name="Corporate")
        self.case = Case.objects.create(
            title="Contract Review",
            description="Vendor agreement review",
            client=self.client_user,
            lawyer=self.lawyer_user,
            category=self.category,
            status="Ongoing",
        )

    def test_overdue_invoice_updated_on_fetch_and_pdf_downloads(self):
        Invoice.objects.create(
            case=self.case,
            client=self.client_user,
            amount="4500.00",
            due_date=timezone.now().date() - timedelta(days=2),
            status="PENDING",
        )
        self.client.force_authenticate(user=self.client_user)
        res = self.client.get("/api/billing/invoices/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data[0]["status"], "OVERDUE")

        inv_id = res.data[0]["id"]
        pdf_res = self.client.get(f"/api/billing/invoices/{inv_id}/download_invoice/")
        self.assertEqual(pdf_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_res["Content-Type"], "application/pdf")

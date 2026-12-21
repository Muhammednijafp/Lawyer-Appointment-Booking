from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import LawyerProfile, User


class AccountsVerificationTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_user", email="admin@test.com", password="Password123!", role="ADMIN"
        )
        self.client_user = User.objects.create_user(
            username="client_user", email="client@test.com", password="Password123!", role="CLIENT"
        )

    def test_lawyer_registration_requires_bar_council_id(self):
        url = reverse("register")
        res = self.client.post(url, {
            "username": "adv_nobar",
            "email": "nobar@test.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "role": "LAWYER",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("bar_council_number", res.data)

    def test_lawyer_registration_and_verification_lifecycle(self):
        url = reverse("register")
        res = self.client.post(url, {
            "username": "adv_valid",
            "email": "adv@test.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "role": "LAWYER",
            "bar_council_number": "KL/2026/001",
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        lawyer = User.objects.get(username="adv_valid")
        profile = LawyerProfile.objects.get(user=lawyer)
        self.assertEqual(profile.verification_status, "NOT_APPLIED")
        self.assertFalse(profile.is_verified)

        # Lawyer applies for directory listing
        self.client.force_authenticate(user=lawyer)
        apply_res = self.client.post(reverse("apply_listing"), {
            "bar_council_number": "KL/2026/001",
            "specialization": "Civil",
            "court_level": "High",
            "experience_years": 6,
            "consultation_fee": "2500.00",
            "city": "Kochi",
            "state": "Kerala",
            "bio": "High Court civil litigator.",
        })
        self.assertEqual(apply_res.status_code, status.HTTP_200_OK)
        profile.refresh_from_db()
        self.assertEqual(profile.verification_status, "PENDING")

        # Non-admin cannot view pending queue or approve
        self.client.force_authenticate(user=self.client_user)
        pending_res = self.client.get(reverse("lawyer_list") + "?verified=pending")
        self.assertEqual(pending_res.status_code, status.HTTP_403_FORBIDDEN)
        approve_forbidden = self.client.post(reverse("verify_lawyer", args=[lawyer.id]), {"action": "approve"})
        self.assertEqual(approve_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Admin approves lawyer
        self.client.force_authenticate(user=self.admin)
        approve_res = self.client.post(reverse("verify_lawyer", args=[lawyer.id]), {"action": "approve"})
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        profile.refresh_from_db()
        self.assertTrue(profile.is_verified)
        self.assertEqual(profile.verification_status, "APPROVED")

    def test_lawyer_list_ignores_unsafe_sort_parameter(self):
        res = self.client.get(reverse("lawyer_list") + "?sort=user__password")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_profile_image_rejects_invalid_extension(self):
        self.client.force_authenticate(user=self.client_user)
        bad_file = SimpleUploadedFile("malware.exe", b"MZ...", content_type="application/octet-stream")
        res = self.client.patch(reverse("current_user"), {"profile_image": bad_file}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("profile_image", res.data)

    def test_jwt_login_refresh_and_current_user(self):
        # Register new client
        reg_res = self.client.post(reverse("register"), {
            "username": "jwt_client",
            "email": "jwt@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "role": "CLIENT",
        })
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)

        # Obtain JWT pair
        token_res = self.client.post(reverse("token_obtain"), {
            "username": "jwt_client",
            "password": "Password123!",
        })
        self.assertEqual(token_res.status_code, status.HTTP_200_OK)
        access = token_res.data["access"]
        refresh = token_res.data["refresh"]

        # Fetch /accounts/me/ with Bearer token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me_res = self.client.get(reverse("current_user"))
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["username"], "jwt_client")
        self.assertEqual(me_res.data["role"], "CLIENT")

        # Refresh access token
        self.client.credentials()
        refresh_res = self.client.post(reverse("token_refresh"), {"refresh": refresh})
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)

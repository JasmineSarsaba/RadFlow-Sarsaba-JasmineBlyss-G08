from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountTests(TestCase):

    def setUp(self):
        self.patient = User.objects.create_user(
            email="patient@example.com",
            password="TestPassword123!",
            first_name="Test",
            last_name="Patient",
            contact_number="09123456789",
            role="PATIENT",
        )

        self.staff = User.objects.create_user(
            email="staff@example.com",
            password="TestPassword123!",
            first_name="Test",
            last_name="Staff",
            contact_number="09987654321",
            role="STAFF",
        )

    def test_patient_can_register(self):
        response = self.client.post(
            reverse("register"),
            {
                "first_name": "New",
                "last_name": "Patient",
                "email": "newpatient@example.com",
                "contact_number": "09112223333",
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            User.objects.filter(
                email="newpatient@example.com",
                role="PATIENT",
            ).exists()
        )

    def test_registration_rejects_duplicate_email(self):
        response = self.client.post(
            reverse("register"),
            {
                "first_name": "Another",
                "last_name": "Patient",
                "email": "PATIENT@example.com",
                "contact_number": "09112223333",
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact="patient@example.com").count(), 1)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("register"),
            {
                "first_name": "New",
                "last_name": "Patient",
                "email": "newpatient@example.com",
                "contact_number": "09112223333",
                "password1": "StrongPassword123!",
                "password2": "DifferentPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            User.objects.filter(
                email="newpatient@example.com"
            ).exists()
        )

    def test_user_can_login_with_email(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "patient@example.com",
                "password": "TestPassword123!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            self.patient.pk,
        )

    def test_login_rejects_invalid_credentials(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "patient@example.com",
                "password": "WrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.client.force_login(self.patient)

        response = self.client.get(
            reverse("logout")
        )

        self.assertEqual(response.status_code, 405)

    def test_user_can_logout(self):
        self.client.force_login(self.patient)

        response = self.client.post(
            reverse("logout")
        )

        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_patient_sees_patient_dashboard(self):
        self.client.force_login(self.patient)

        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "accounts/patient_dashboard.html",
        )

    def test_staff_sees_staff_dashboard(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "accounts/staff_dashboard.html",
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.status_code, 302)

    def test_profile_requires_login(self):
        response = self.client.get(
            reverse("profile")
        )

        self.assertEqual(response.status_code, 302)

    def test_patient_can_update_own_profile(self):
        self.client.force_login(self.patient)

        response = self.client.post(
            reverse("profile"),
            {
                "first_name": "Updated",
                "last_name": "Patient",
                "email": "updated@example.com",
                "contact_number": "09123456780",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.patient.refresh_from_db()

        self.assertEqual(self.patient.first_name, "Updated")
        self.assertEqual(self.patient.email, "updated@example.com")
        self.assertEqual(
            self.patient.contact_number,
            "09123456780",
        )

    def test_profile_rejects_duplicate_email(self):
        self.client.force_login(self.patient)

        response = self.client.post(
            reverse("profile"),
            {
                "first_name": "Test",
                "last_name": "Patient",
                "email": "staff@example.com",
                "contact_number": "09123456789",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.patient.refresh_from_db()

        self.assertEqual(
            self.patient.email,
            "patient@example.com",
        )

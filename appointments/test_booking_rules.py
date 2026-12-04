from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment, Equipment, ImagingService, Modality, TimeSlot

User = get_user_model()


class BookingRulesTests(TestCase):
    """Business-rule and access tests added in PD3 hardening."""

    def setUp(self):
        self.patient = User.objects.create_user(
            email="rules.patient@example.com", password="TestPassword123!",
            first_name="Rules", last_name="Patient",
            contact_number="09123456789", role="PATIENT",
        )
        modality = Modality.objects.create(name="X-ray")
        self.service = ImagingService.objects.create(
            modality=modality, service_name="Chest X-ray", duration_minutes=15,
        )
        self.machine_1 = Equipment.objects.create(
            modality=modality, equipment_code="XR-1", equipment_name="X-ray 1",
        )
        self.machine_2 = Equipment.objects.create(
            modality=modality, equipment_code="XR-2", equipment_name="X-ray 2",
        )
        self.day = timezone.localdate() + timedelta(days=3)
        self.slot_9 = self.make_slot(self.machine_1, 9, 10)
        self.slot_9_other_machine = self.make_slot(self.machine_2, 9, 10)
        self.slot_11 = self.make_slot(self.machine_1, 11, 12)

    def make_slot(self, equipment, start, end):
        return TimeSlot.objects.create(
            equipment=equipment, slot_date=self.day,
            start_time=time(start), end_time=time(end),
        )

    def book(self, slot):
        return self.client.post(reverse("book_appointment"), {
            "service": self.service.pk, "time_slot": slot.pk, "remarks": "",
        })

    def test_booking_rejects_overlapping_appointment(self):
        self.client.force_login(self.patient)
        self.book(self.slot_9)
        response = self.book(self.slot_9_other_machine)

        self.assertContains(response, "already have another appointment")
        self.assertEqual(Appointment.objects.filter(patient=self.patient).count(), 1)

    def test_booking_allows_non_overlapping_slot_on_same_day(self):
        self.client.force_login(self.patient)
        self.book(self.slot_9)
        self.book(self.slot_11)

        self.assertEqual(Appointment.objects.filter(patient=self.patient).count(), 2)

    def test_cancelled_appointment_does_not_block_new_booking(self):
        self.client.force_login(self.patient)
        self.book(self.slot_9)
        appointment = Appointment.objects.get(patient=self.patient)
        self.client.post(reverse("cancel_appointment", args=[appointment.pk]))
        self.book(self.slot_9_other_machine)

        active = Appointment.objects.filter(
            patient=self.patient, appointment_status=Appointment.Status.SCHEDULED,
        )
        self.assertEqual(active.count(), 1)

    def test_invalid_appointment_id_returns_custom_404(self):
        self.client.force_login(self.patient)
        response = self.client.post(reverse("cancel_appointment", args=[99999]))

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")

    def test_anonymous_user_cannot_cancel_appointment(self):
        self.client.force_login(self.patient)
        self.book(self.slot_9)
        appointment = Appointment.objects.get(patient=self.patient)
        self.client.logout()

        response = self.client.post(reverse("cancel_appointment", args=[appointment.pk]))

        self.assertEqual(response.status_code, 302)
        appointment.refresh_from_db()
        self.assertEqual(appointment.appointment_status, Appointment.Status.SCHEDULED)

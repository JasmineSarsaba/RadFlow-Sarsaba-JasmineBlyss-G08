from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Appointment,
    AppointmentLog,
    Equipment,
    ImagingService,
    Modality,
    TimeSlot,
)

User = get_user_model()


class AppointmentTests(TestCase):

    def setUp(self):
        self.patient = User.objects.create_user(
            email="patient@example.com",
            password="TestPassword123!",
            first_name="Test",
            last_name="Patient",
            contact_number="09123456789",
            role="PATIENT",
        )

        self.other_patient = User.objects.create_user(
            email="other@example.com",
            password="TestPassword123!",
            first_name="Other",
            last_name="Patient",
            contact_number="09987654321",
            role="PATIENT",
        )

        self.staff = User.objects.create_user(
            email="staff@example.com",
            password="TestPassword123!",
            first_name="Test",
            last_name="Staff",
            contact_number="09111222333",
            role="STAFF",
        )

        self.modality = Modality.objects.create(
            name="X-Ray",
            description="X-Ray imaging",
        )

        self.other_modality = Modality.objects.create(
            name="Ultrasound",
            description="Ultrasound imaging",
        )

        self.service = ImagingService.objects.create(
            modality=self.modality,
            service_name="Chest X-Ray",
            description="Chest imaging",
            duration_minutes=30,
            is_active=True,
        )

        self.equipment = Equipment.objects.create(
            modality=self.modality,
            equipment_code="XRAY-001",
            equipment_name="X-Ray Machine 1",
            equipment_status=Equipment.Status.AVAILABLE,
        )

        self.other_equipment = Equipment.objects.create(
            modality=self.other_modality,
            equipment_code="US-001",
            equipment_name="Ultrasound Machine 1",
            equipment_status=Equipment.Status.AVAILABLE,
        )

        future_date = timezone.localdate() + timedelta(days=3)

        self.time_slot = TimeSlot.objects.create(
            equipment=self.equipment,
            slot_date=future_date,
            start_time="10:00",
            end_time="10:30",
            slot_status=TimeSlot.Status.OPEN,
        )

        self.other_time_slot = TimeSlot.objects.create(
            equipment=self.other_equipment,
            slot_date=future_date,
            start_time="11:00",
            end_time="11:30",
            slot_status=TimeSlot.Status.OPEN,
        )

    def create_appointment(self, patient=None):
        """Helper for creating an existing appointment."""

        appointment = Appointment.objects.create(
            patient=patient or self.patient,
            service=self.service,
            time_slot=self.time_slot,
            appointment_status=Appointment.Status.SCHEDULED,
            remarks="Test appointment",
        )

        self.time_slot.slot_status = TimeSlot.Status.BOOKED
        self.time_slot.save(update_fields=["slot_status"])

        return appointment

    def test_booking_requires_login(self):
        response = self.client.get(
            reverse("book_appointment")
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_patient_can_book_available_slot(self):
        self.client.force_login(self.patient)

        response = self.client.post(
            reverse("book_appointment"),
            {
                "service": self.service.pk,
                "time_slot": self.time_slot.pk,
                "remarks": "Please confirm my appointment.",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)

        appointment = Appointment.objects.get()

        self.assertEqual(appointment.patient, self.patient)
        self.assertEqual(
            appointment.appointment_status,
            Appointment.Status.SCHEDULED,
        )

        self.time_slot.refresh_from_db()
        self.assertEqual(
            self.time_slot.slot_status,
            TimeSlot.Status.BOOKED,
        )

        self.assertTrue(
            AppointmentLog.objects.filter(
                appointment=appointment,
                new_status=Appointment.Status.SCHEDULED,
            ).exists()
        )

    def test_booking_rejects_incompatible_equipment(self):
        self.client.force_login(self.patient)

        response = self.client.post(
            reverse("book_appointment"),
            {
                "service": self.service.pk,
                "time_slot": self.other_time_slot.pk,
                "remarks": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 0)

        self.other_time_slot.refresh_from_db()
        self.assertEqual(
            self.other_time_slot.slot_status,
            TimeSlot.Status.OPEN,
        )

    def test_patient_can_only_view_own_appointments(self):
        self.create_appointment(patient=self.patient)

        other_slot = TimeSlot.objects.create(
            equipment=self.equipment,
            slot_date=timezone.localdate() + timedelta(days=4),
            start_time="12:00",
            end_time="12:30",
            slot_status=TimeSlot.Status.BOOKED,
        )

        Appointment.objects.create(
            patient=self.other_patient,
            service=self.service,
            time_slot=other_slot,
            appointment_status=Appointment.Status.SCHEDULED,
        )

        self.client.force_login(self.patient)

        response = self.client.get(
            reverse("my_appointments")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["appointments"]), 1)
        self.assertEqual(
            response.context["appointments"][0].patient,
            self.patient,
        )

    def test_patient_cannot_cancel_another_patients_appointment(self):
        appointment = self.create_appointment(
            patient=self.other_patient
        )

        self.client.force_login(self.patient)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[appointment.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

        appointment.refresh_from_db()
        self.assertEqual(
            appointment.appointment_status,
            Appointment.Status.SCHEDULED,
        )

    def test_patient_cannot_reschedule_another_patients_appointment(self):
        appointment = self.create_appointment(
            patient=self.other_patient
        )

        self.client.force_login(self.patient)

        response = self.client.get(
            reverse(
                "reschedule_appointment",
                args=[appointment.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_patient_can_cancel_own_appointment(self):
        appointment = self.create_appointment()

        self.client.force_login(self.patient)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[appointment.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        appointment.refresh_from_db()
        self.time_slot.refresh_from_db()

        self.assertEqual(
            appointment.appointment_status,
            Appointment.Status.CANCELLED,
        )

        self.assertEqual(
            self.time_slot.slot_status,
            TimeSlot.Status.OPEN,
        )

    def test_patient_cannot_access_staff_appointment_management(self):
        self.client.force_login(self.patient)

        response = self.client.get(
            reverse("staff_appointments")
        )

        self.assertNotEqual(response.status_code, 200)

    def test_staff_can_view_appointment_management(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("staff_appointments")
        )

        self.assertEqual(response.status_code, 200)

    def test_staff_can_start_appointment(self):
        appointment = self.create_appointment()

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "update_appointment_status",
                args=[appointment.pk],
            ),
            {"status": Appointment.Status.IN_PROGRESS},
        )

        self.assertEqual(response.status_code, 302)

        appointment.refresh_from_db()
        self.equipment.refresh_from_db()

        self.assertEqual(
            appointment.appointment_status,
            Appointment.Status.IN_PROGRESS,
        )

        self.assertEqual(
            self.equipment.equipment_status,
            Equipment.Status.IN_USE,
        )

        self.assertTrue(
            AppointmentLog.objects.filter(
                appointment=appointment,
                new_status=Appointment.Status.IN_PROGRESS,
            ).exists()
        )


    def test_staff_can_cancel_appointment_and_reopen_time_slot(self):
        appointment = self.create_appointment()

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "update_appointment_status",
                args=[appointment.pk],
            ),
            {"status": Appointment.Status.CANCELLED},
        )

        self.assertEqual(response.status_code, 302)

        appointment.refresh_from_db()
        self.time_slot.refresh_from_db()

        self.assertEqual(
            appointment.appointment_status,
            Appointment.Status.CANCELLED,
        )

        self.assertEqual(
            self.time_slot.slot_status,
            TimeSlot.Status.OPEN,
        )

        self.assertTrue(
            AppointmentLog.objects.filter(
                appointment=appointment,
                old_status=Appointment.Status.SCHEDULED,
                new_status=Appointment.Status.CANCELLED,
            ).exists()
        )

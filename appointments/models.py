import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError


class Modality(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class ImagingService(models.Model):
    modality = models.ForeignKey(
        Modality,
        on_delete=models.PROTECT,
        related_name="imaging_services"
    )
    service_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=30)
    preparation_notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.service_name


class Equipment(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "Available", "Available"
        IN_USE = "In Use", "In Use"
        UNAVAILABLE = "Unavailable", "Unavailable"

    modality = models.ForeignKey(
        Modality,
        on_delete=models.PROTECT,
        related_name="equipment"
    )
    equipment_code = models.CharField(max_length=30, unique=True)
    equipment_name = models.CharField(max_length=100)
    location = models.CharField(max_length=100, blank=True)
    equipment_status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.AVAILABLE
    )

    def __str__(self):
        return f"{self.equipment_code} - {self.equipment_name}"


class TimeSlot(models.Model):

    class Status(models.TextChoices):
        OPEN = "Open", "Open"
        BOOKED = "Booked", "Booked"
        CLOSED = "Closed", "Closed"

    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT,
        related_name="time_slots"
    )
    slot_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN
    )

    class Meta:
        ordering = ["slot_date", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=models.F("start_time")),
                name="slot_end_after_start"
            ),
            models.UniqueConstraint(
                fields=["equipment", "slot_date", "start_time"],
                name="unique_equipment_slot_start"
            )
        ]

    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    "End time must be later than start time."
                )

    def __str__(self):
        return f"{self.equipment} - {self.slot_date} ({self.start_time})"


class Appointment(models.Model):

    class Status(models.TextChoices):
        SCHEDULED = "Scheduled", "Scheduled"
        RESCHEDULED = "Rescheduled", "Rescheduled"
        IN_PROGRESS = "In Progress", "In Progress"
        COMPLETED = "Completed", "Completed"
        CANCELLED = "Cancelled", "Cancelled"

    reference_number = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="appointments"
    )
    service = models.ForeignKey(
        ImagingService,
        on_delete=models.PROTECT,
        related_name="appointments"
    )
    time_slot = models.ForeignKey(
        TimeSlot,
        on_delete=models.PROTECT,
        related_name="appointments"
    )
    appointment_status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.SCHEDULED
    )
    remarks = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["time_slot"],
                condition=Q(
                    appointment_status__in=[
                        "Scheduled",
                        "Rescheduled",
                        "In Progress"
                    ]
                ),
                name="one_active_appointment_per_slot"
            )
        ]

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = (
                f"RF-{uuid.uuid4().hex[:10].upper()}"
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_number} - {self.patient.email}"


class AppointmentLog(models.Model):
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.PROTECT,
        related_name="logs"
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="appointment_logs"
    )
    old_status = models.CharField(max_length=15, blank=True)
    new_status = models.CharField(max_length=15)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self):
        return (
            f"{self.appointment.reference_number}: "
            f"{self.old_status} → {self.new_status}"
        )
from django import forms
from django.utils import timezone

from .models import Appointment, ImagingService, TimeSlot


class AppointmentBookingForm(forms.ModelForm):

    class Meta:
        model = Appointment
        fields = ["service", "time_slot", "remarks"]

        widgets = {
            "service": forms.Select(attrs={
                "class": "form-input",
            }),
            "time_slot": forms.Select(attrs={
                "class": "form-input",
            }),
            "remarks": forms.Textarea(attrs={
                "class": "form-input",
                "rows": 3,
                "placeholder": "Additional information (optional)",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["service"].queryset = ImagingService.objects.filter(
            is_active=True
        ).order_by("service_name")

        self.fields["time_slot"].queryset = TimeSlot.objects.filter(
            slot_status=TimeSlot.Status.OPEN,
            slot_date__gte=timezone.localdate(),
            equipment__equipment_status="Available",
        ).select_related(
            "equipment",
            "equipment__modality"
        ).order_by("slot_date", "start_time")

    def clean(self):
        cleaned_data = super().clean()

        service = cleaned_data.get("service")
        time_slot = cleaned_data.get("time_slot")

        if service and time_slot:

            if service.modality_id != time_slot.equipment.modality_id:
                self.add_error(
                    "time_slot",
                    "The selected equipment does not support this imaging service."
                )

            if time_slot.slot_status != TimeSlot.Status.OPEN:
                self.add_error(
                    "time_slot",
                    "This time slot is no longer available."
                )

            if time_slot.slot_date < timezone.localdate():
                self.add_error(
                    "time_slot",
                    "You cannot book an appointment for a past date."
                )

            if Appointment.objects.filter(
                time_slot=time_slot,
                appointment_status__in=[
                    Appointment.Status.SCHEDULED,
                    Appointment.Status.RESCHEDULED,
                    Appointment.Status.IN_PROGRESS,
                ]
            ).exists():
                self.add_error(
                    "time_slot",
                    "This time slot has already been booked."
                )

        return cleaned_data
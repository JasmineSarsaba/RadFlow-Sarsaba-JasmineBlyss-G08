from django import forms
from django.utils import timezone
from django.db.models import Q

from .models import Appointment, ImagingService, TimeSlot

class ModalitySelect(forms.Select):
    """Select that adds data-modality to each option so the page can
    show only the time slots that match the chosen imaging service."""

    def create_option(self, name, value, label, selected, index,
                      subindex=None, attrs=None):
        option = super().create_option(
            name, value, label, selected, index,
            subindex=subindex, attrs=attrs
        )
        instance = getattr(value, "instance", None)

        if instance is not None:
            modality_id = getattr(instance, "modality_id", None)
            if modality_id is None:
                modality_id = instance.equipment.modality_id
            option["attrs"]["data-modality"] = modality_id

        return option


class AppointmentBookingForm(forms.ModelForm):

    class Meta:
        model = Appointment
        fields = ["service", "time_slot", "remarks"]

        widgets = {
            "service": ModalitySelect(attrs={
            "class": "form-input",
            }),
            "time_slot": ModalitySelect(attrs={
                "class": "form-input",
            }),
            "remarks": forms.Textarea(attrs={
                "class": "form-input",
                "rows": 3,
                "placeholder": "Additional information (optional)",
            }),
        }

    def __init__(self, *args, patient=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.patient = patient

        self.fields["service"].queryset = ImagingService.objects.filter(
            is_active=True
        ).order_by("service_name")

        today = timezone.localdate()
        current_time = timezone.localtime().time()

        self.fields["time_slot"].queryset = TimeSlot.objects.filter(
            Q(slot_date__gt=today) |
            Q(slot_date=today, start_time__gt=current_time),
            slot_status=TimeSlot.Status.OPEN,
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

            if time_slot.equipment.equipment_status != "Available":
                self.add_error(
                    "time_slot",
                    "The selected equipment is currently unavailable."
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

            # BR-21: a patient may not have two active appointments
            # with overlapping time slots.
            if self.patient is not None:
                overlapping = Appointment.objects.filter(
                    patient=self.patient,
                    time_slot__slot_date=time_slot.slot_date,
                    appointment_status__in=[
                        Appointment.Status.SCHEDULED,
                        Appointment.Status.RESCHEDULED,
                        Appointment.Status.IN_PROGRESS,
                    ],
                    time_slot__start_time__lt=time_slot.end_time,
                    time_slot__end_time__gt=time_slot.start_time,
                )

                if overlapping.exists():
                    self.add_error(
                        "time_slot",
                        "You already have another appointment during this time."
                    )

        return cleaned_data


class AppointmentRescheduleForm(forms.Form):

    time_slot = forms.ModelChoiceField(
        queryset=TimeSlot.objects.none(),
        widget=forms.Select(attrs={
            "class": "form-input",
        }),
        label="New Available Time Slot"
    )

    def __init__(self, *args, appointment=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.appointment = appointment

        if appointment:
            today = timezone.localdate()
            current_time = timezone.localtime().time()

            self.fields["time_slot"].queryset = TimeSlot.objects.filter(
                Q(slot_date__gt=today) |
                Q(slot_date=today, start_time__gt=current_time),
                slot_status=TimeSlot.Status.OPEN,
                equipment__equipment_status="Available",
                equipment__modality=appointment.service.modality,
            ).select_related(
                "equipment",
                "equipment__modality"
            ).order_by("slot_date", "start_time")

    def clean_time_slot(self):
        time_slot = self.cleaned_data["time_slot"]

        if time_slot.slot_status != TimeSlot.Status.OPEN:
            raise forms.ValidationError(
                "This time slot is no longer available."
            )

        if time_slot.equipment.equipment_status != "Available":
            raise forms.ValidationError(
                "The selected equipment is unavailable."
            )

        if time_slot.equipment.modality_id != self.appointment.service.modality_id:
            raise forms.ValidationError(
                "The selected equipment does not support this service."
            )

        today = timezone.localdate()
        current_time = timezone.localtime().time()

        if time_slot.slot_date < today or (
            time_slot.slot_date == today and
            time_slot.start_time <= current_time
        ):
            raise forms.ValidationError(
                "You cannot reschedule to a past time slot."
            )

        overlapping = Appointment.objects.filter(
            patient=self.appointment.patient,
            time_slot__slot_date=time_slot.slot_date,
            appointment_status__in=[
                Appointment.Status.SCHEDULED,
                Appointment.Status.RESCHEDULED,
                Appointment.Status.IN_PROGRESS,
            ]
        ).exclude(
            pk=self.appointment.pk
        ).select_related("time_slot")

        for other in overlapping:
            other_slot = other.time_slot

            if (
                time_slot.start_time < other_slot.end_time and
                time_slot.end_time > other_slot.start_time
            ):
                raise forms.ValidationError(
                    "You already have another appointment during this time."
                )

        return time_slot

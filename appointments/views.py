from datetime import datetime, timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.utils import timezone

from .forms import AppointmentBookingForm, AppointmentRescheduleForm
from .models import Appointment, TimeSlot, AppointmentLog, Equipment


def get_appointment_start(appointment):
    slot = appointment.time_slot

    return timezone.make_aware(
        datetime.combine(slot.slot_date, slot.start_time),
        timezone.get_current_timezone()
    )


@login_required
def book_appointment(request):

    if request.user.role != "PATIENT":
        messages.error(request, "Only patients can book appointments.")
        return redirect("dashboard")

    if request.method == "POST":
        form = AppointmentBookingForm(request.POST, patient=request.user)

        if form.is_valid():
            try:
                with transaction.atomic():
                    time_slot = TimeSlot.objects.select_for_update().get(
                        pk=form.cleaned_data["time_slot"].pk
                    )

                    if time_slot.slot_status != TimeSlot.Status.OPEN:
                        messages.error(
                            request,
                            "Sorry, this time slot is no longer available."
                        )
                        return redirect("book_appointment")

                    if time_slot.equipment.equipment_status != "Available":
                        messages.error(
                            request,
                            "The selected equipment is unavailable."
                        )
                        return redirect("book_appointment")

                    appointment = form.save(commit=False)
                    appointment.patient = request.user
                    appointment.save()

                    time_slot.slot_status = TimeSlot.Status.BOOKED
                    time_slot.save(update_fields=["slot_status"])

                    AppointmentLog.objects.create(
                        appointment=appointment,
                        changed_by=request.user,
                        old_status="",
                        new_status=Appointment.Status.SCHEDULED,
                    )

                messages.success(
                    request,
                    f"Appointment booked successfully! "
                    f"Reference number: {appointment.reference_number}"
                )
                return redirect("my_appointments")

            except IntegrityError:
                messages.error(
                    request,
                    "This time slot has already been booked. Please choose another."
                )
                return redirect("book_appointment")

    else:
        form = AppointmentBookingForm(patient=request.user)

    return render(
        request,
        "appointments/book_appointment.html",
        {"form": form}
    )


@login_required
def my_appointments(request):

    if request.user.role != "PATIENT":
        messages.error(request, "Access denied.")
        return redirect("dashboard")

    appointments = Appointment.objects.filter(
        patient=request.user
    ).select_related(
        "service",
        "time_slot",
        "time_slot__equipment"
    )

    return render(
        request,
        "appointments/my_appointments.html",
        {"appointments": appointments}
    )


@login_required
def cancel_appointment(request, appointment_id):

    if request.user.role != "PATIENT":
        messages.error(request, "Access denied.")
        return redirect("dashboard")

    if request.method != "POST":
        return redirect("my_appointments")

    with transaction.atomic():
        appointment = get_object_or_404(
            Appointment.objects.select_for_update(),
            pk=appointment_id,
            patient=request.user
        )

        if appointment.appointment_status not in [
            Appointment.Status.SCHEDULED,
            Appointment.Status.RESCHEDULED
        ]:
            messages.error(
                request,
                "This appointment can no longer be cancelled."
            )
            return redirect("my_appointments")

        appointment_start = get_appointment_start(appointment)

        if appointment_start < timezone.now() + timedelta(hours=2):
            messages.error(
                request,
                "Appointments can only be cancelled at least 2 hours before their start time."
            )
            return redirect("my_appointments")

        old_status = appointment.appointment_status

        time_slot = TimeSlot.objects.select_for_update().get(
            pk=appointment.time_slot_id
        )

        appointment.appointment_status = Appointment.Status.CANCELLED
        appointment.save(update_fields=[
            "appointment_status",
            "updated_at"
        ])

        time_slot.slot_status = TimeSlot.Status.OPEN
        time_slot.save(update_fields=["slot_status"])

        AppointmentLog.objects.create(
            appointment=appointment,
            changed_by=request.user,
            old_status=old_status,
            new_status=Appointment.Status.CANCELLED
        )

    messages.success(
        request,
        f"Appointment {appointment.reference_number} cancelled successfully."
    )

    return redirect("my_appointments")


@login_required
def reschedule_appointment(request, appointment_id):

    if request.user.role != "PATIENT":
        messages.error(request, "Access denied.")
        return redirect("dashboard")

    appointment = get_object_or_404(
        Appointment,
        pk=appointment_id,
        patient=request.user
    )

    if appointment.appointment_status not in [
        Appointment.Status.SCHEDULED,
        Appointment.Status.RESCHEDULED
    ]:
        messages.error(
            request,
            "This appointment cannot be rescheduled."
        )
        return redirect("my_appointments")

    appointment_start = get_appointment_start(appointment)

    if appointment_start < timezone.now() + timedelta(hours=2):
        messages.error(
            request,
            "Appointments can only be rescheduled at least 2 hours before their start time."
        )
        return redirect("my_appointments")

    if request.method == "POST":
        form = AppointmentRescheduleForm(
            request.POST,
            appointment=appointment
        )

        if form.is_valid():
            try:
                with transaction.atomic():

                    appointment = Appointment.objects.select_for_update().get(
                        pk=appointment_id,
                        patient=request.user
                    )

                    old_slot = TimeSlot.objects.select_for_update().get(
                        pk=appointment.time_slot_id
                    )

                    new_slot = TimeSlot.objects.select_for_update().get(
                        pk=form.cleaned_data["time_slot"].pk
                    )

                    if appointment.appointment_status not in [
                        Appointment.Status.SCHEDULED,
                        Appointment.Status.RESCHEDULED
                    ]:
                        messages.error(
                            request,
                            "This appointment can no longer be rescheduled."
                        )
                        return redirect("my_appointments")

                    if get_appointment_start(appointment) < timezone.now() + timedelta(hours=2):
                        messages.error(
                            request,
                            "The appointment is now within the 2-hour rescheduling limit."
                        )
                        return redirect("my_appointments")

                    if new_slot.slot_status != TimeSlot.Status.OPEN:
                        messages.error(
                            request,
                            "The selected time slot is no longer available."
                        )
                        return redirect(
                            "reschedule_appointment",
                            appointment_id=appointment_id
                        )

                    if new_slot.equipment.equipment_status != "Available":
                        messages.error(
                            request,
                            "The selected equipment is unavailable."
                        )
                        return redirect(
                            "reschedule_appointment",
                            appointment_id=appointment_id
                        )

                    old_status = appointment.appointment_status

                    old_slot.slot_status = TimeSlot.Status.OPEN
                    old_slot.save(update_fields=["slot_status"])

                    new_slot.slot_status = TimeSlot.Status.BOOKED
                    new_slot.save(update_fields=["slot_status"])

                    appointment.time_slot = new_slot
                    appointment.appointment_status = Appointment.Status.RESCHEDULED
                    appointment.save(update_fields=[
                        "time_slot",
                        "appointment_status",
                        "updated_at"
                    ])

                    AppointmentLog.objects.create(
                        appointment=appointment,
                        changed_by=request.user,
                        old_status=old_status,
                        new_status=Appointment.Status.RESCHEDULED
                    )

                messages.success(
                    request,
                    f"Appointment {appointment.reference_number} rescheduled successfully."
                )

                return redirect("my_appointments")

            except IntegrityError:
                messages.error(
                    request,
                    "The selected time slot has already been booked. Please choose another."
                )

    else:
        form = AppointmentRescheduleForm(
            appointment=appointment
        )

    return render(
        request,
        "appointments/reschedule_appointment.html",
        {
            "form": form,
            "appointment": appointment
        }
    )


@login_required
def staff_appointments(request):
    if request.user.role != "STAFF":
        messages.error(request, "Only authorized staff can access this page.")
        return redirect("dashboard")

    appointments = Appointment.objects.select_related(
        "patient",
        "service",
        "time_slot",
        "time_slot__equipment",
    ).order_by("-created_at")

    return render(
        request,
        "appointments/staff_appointments.html",
        {"appointments": appointments}
    )

@login_required
def update_appointment_status(request, appointment_id):
    if request.user.role != "STAFF":
        messages.error(
            request,
            "Only authorized staff can update appointments."
        )
        return redirect("dashboard")

    if request.method != "POST":
        return redirect("staff_appointments")

    with transaction.atomic():
        appointment = get_object_or_404(
            Appointment.objects.select_for_update().select_related(
                "time_slot__equipment"
            ),
            pk=appointment_id
        )

        new_status = request.POST.get("status")
        old_status = appointment.appointment_status

        # Lock the appointment's time slot before changing its status.
        time_slot = TimeSlot.objects.select_for_update().get(
            pk=appointment.time_slot_id
        )

        equipment = time_slot.equipment

        allowed_transitions = {
            Appointment.Status.SCHEDULED: [
                Appointment.Status.IN_PROGRESS,
                Appointment.Status.CANCELLED,
            ],
            Appointment.Status.RESCHEDULED: [
                Appointment.Status.IN_PROGRESS,
                Appointment.Status.CANCELLED,
            ],
            Appointment.Status.IN_PROGRESS: [
                Appointment.Status.COMPLETED,
            ],
        }

        if new_status not in allowed_transitions.get(old_status, []):
            messages.error(
                request,
                "Invalid appointment status transition."
            )
            return redirect("staff_appointments")

        if new_status == Appointment.Status.IN_PROGRESS:
            if equipment.equipment_status != Equipment.Status.AVAILABLE:
                messages.error(
                    request,
                    "This equipment is not available."
                )
                return redirect("staff_appointments")

            equipment.equipment_status = Equipment.Status.IN_USE
            equipment.save(update_fields=["equipment_status"])

        elif new_status == Appointment.Status.COMPLETED:
            equipment.equipment_status = Equipment.Status.AVAILABLE
            equipment.save(update_fields=["equipment_status"])

        elif new_status == Appointment.Status.CANCELLED:
            # Release the reserved time slot.
            time_slot.slot_status = TimeSlot.Status.OPEN
            time_slot.save(update_fields=["slot_status"])

        appointment.appointment_status = new_status
        appointment.save(update_fields=[
            "appointment_status",
            "updated_at"
        ])

        AppointmentLog.objects.create(
            appointment=appointment,
            changed_by=request.user,
            old_status=old_status,
            new_status=new_status
        )

    messages.success(
        request,
        f"Appointment {appointment.reference_number} updated to {new_status}."
    )

    return redirect("staff_appointments")

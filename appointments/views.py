from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError

from .forms import AppointmentBookingForm
from .models import Appointment, TimeSlot, AppointmentLog


@login_required
def book_appointment(request):

    if request.user.role != "PATIENT":
        messages.error(request, "Only patients can book appointments.")
        return redirect("dashboard")

    if request.method == "POST":
        form = AppointmentBookingForm(request.POST)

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
        form = AppointmentBookingForm()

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
from django.contrib import admin
from .models import (
    Modality,
    ImagingService,
    Equipment,
    TimeSlot,
    Appointment,
    AppointmentLog,
)


@admin.register(Modality)
class ModalityAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(ImagingService)
class ImagingServiceAdmin(admin.ModelAdmin):
    list_display = ("service_name", "modality", "duration_minutes", "is_active")
    list_filter = ("modality", "is_active")
    search_fields = ("service_name",)


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("equipment_code", "equipment_name", "modality", "equipment_status")
    list_filter = ("modality", "equipment_status")
    search_fields = ("equipment_code", "equipment_name")


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ("equipment", "slot_date", "start_time", "end_time", "slot_status")
    list_filter = ("slot_date", "slot_status", "equipment")
    ordering = ("slot_date", "start_time")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("reference_number", "patient", "service", "time_slot", "appointment_status")
    list_filter = ("appointment_status", "created_at")
    search_fields = ("reference_number", "patient__email")


@admin.register(AppointmentLog)
class AppointmentLogAdmin(admin.ModelAdmin):
    list_display = ("appointment", "changed_by", "old_status", "new_status", "changed_at")
    list_filter = ("new_status", "changed_at")
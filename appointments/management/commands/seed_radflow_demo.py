
from datetime import datetime, timedelta, time

from django.core.management.base import BaseCommand
from django.utils import timezone

from appointments.models import (
    Modality,
    ImagingService,
    Equipment,
    TimeSlot,
)


class Command(BaseCommand):
    help = "Create sample imaging services, equipment, and future time slots for demonstration."

    def handle(self, *args, **options):
        definitions = [
            {
                "modality": "X-ray",
                "modality_description": "General radiography",
                "service": "Chest X-ray",
                "duration": 15,
                "preparation": "Remove metal objects before imaging.",
                "equipment_code": "XR-001",
                "equipment_name": "X-ray Machine 1",
                "location": "Radiology Room 1",
            },
            {
                "modality": "CT",
                "modality_description": "Computed tomography",
                "service": "CT Scan",
                "duration": 30,
                "preparation": "Follow the facility's preparation instructions.",
                "equipment_code": "CT-001",
                "equipment_name": "CT Scanner 1",
                "location": "CT Room 1",
            },
            {
                "modality": "Ultrasound",
                "modality_description": "Ultrasound imaging",
                "service": "Abdominal Ultrasound",
                "duration": 30,
                "preparation": "Follow the facility's fasting instructions.",
                "equipment_code": "US-001",
                "equipment_name": "Ultrasound Machine 1",
                "location": "Ultrasound Room 1",
            },
        ]

        created_slots = 0

        for item in definitions:
            modality, _ = Modality.objects.get_or_create(
                name=item["modality"],
                defaults={
                    "description": item["modality_description"]
                },
            )

            ImagingService.objects.get_or_create(
                modality=modality,
                service_name=item["service"],
                defaults={
                    "description": item["modality_description"],
                    "duration_minutes": item["duration"],
                    "preparation_notes": item["preparation"],
                    "is_active": True,
                },
            )

            equipment, _ = Equipment.objects.get_or_create(
                equipment_code=item["equipment_code"],
                defaults={
                    "modality": modality,
                    "equipment_name": item["equipment_name"],
                    "location": item["location"],
                    "equipment_status": Equipment.Status.AVAILABLE,
                },
            )

            today = timezone.localdate()
            current_time = timezone.localtime().time()

            for day in range(1, 8):
                slot_date = today + timedelta(days=day)

                for hour in (9, 10, 13, 14):
                    start_time = time(hour=hour)

                    if (
                        slot_date == today
                        and start_time <= current_time
                    ):
                        continue

                    end_datetime = (
                        datetime.combine(slot_date, start_time)
                        + timedelta(minutes=item["duration"])
                    )

                    _, was_created = TimeSlot.objects.get_or_create(
                        equipment=equipment,
                        slot_date=slot_date,
                        start_time=start_time,
                        defaults={
                            "end_time": end_datetime.time(),
                            "slot_status": TimeSlot.Status.OPEN,
                        },
                    )

                    if was_created:
                        created_slots += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready! Created {created_slots} future time slots."
            )
        )

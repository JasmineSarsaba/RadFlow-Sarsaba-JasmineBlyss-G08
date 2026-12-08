from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()

# Demo accounts for graders. These are TEST passwords only.
DEMO_PASSWORD = "RadFlowDemo#2026"
DEMO_ACCOUNTS = [
    ("patient@radflow.test", "Demo", "Patient", "09170000001", "PATIENT"),
    ("staff@radflow.test", "Demo", "Staff", "09170000002", "STAFF"),
]


class Command(BaseCommand):
    help = "Create one demo account per role (safe to run repeatedly)."

    def handle(self, *args, **options):
        for email, first, last, phone, role in DEMO_ACCOUNTS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "contact_number": phone,
                    "role": role,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            self.stdout.write(f"{'Created' if created else 'Exists'}: {email} ({role})")

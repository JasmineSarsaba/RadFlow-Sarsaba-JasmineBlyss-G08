# RadFlow

Full-stack Django application using Django templates for the frontend and Supabase PostgreSQL for the database.

## Core Feature: Appointment Booking and Management

Patients can book diagnostic imaging appointments, view their appointments, and manage eligible bookings. Healthcare staff can view appointments and update their statuses.

**Patients**

- **Book appointments** – select an available imaging service and future time slot.
- **My Appointments** – view their own appointment records and current statuses.
- **Reschedule appointments** – select another available time slot for an eligible appointment.
- **Cancel appointments** – cancel eligible appointments while following the scheduling rules.

**Healthcare Staff**

- **Appointment Management** – view patient appointments, including the imaging service, equipment, schedule, and appointment status.
- **Update appointment status** – update appointments through the supported workflow: Scheduled or Rescheduled → In Progress → Completed. Eligible appointments may also be Cancelled.

**Appointment Statuses**

- Scheduled
- Rescheduled
- In Progress
- Completed
- Cancelled

**Relationships**

The implemented appointment feature includes the following database relationships:

- `Modality` 1–* `ImagingService`
- `Modality` 1–* `Equipment`
- `Equipment` 1–* `TimeSlot`
- `User` 1–* `Appointment` as the patient
- `ImagingService` 1–* `Appointment`
- `TimeSlot` 1–* `Appointment` (with a database constraint preventing multiple active appointments for the same slot)
- `Appointment` 1–* `AppointmentLog`
- `User` 1–* `AppointmentLog` as `changed_by`

**Business Rules Enforced**

- Only logged-in users can access protected appointment pages.
- Patients can only view and manage their own appointments.
- Only staff can access staff appointment management.
- Only active imaging services can be selected for booking.
- Only future open time slots with available equipment can be selected.
- Imaging service modality must match the equipment modality.
- A time slot must have a valid start and end time.
- A time slot cannot receive multiple active appointments.
- Patients must follow the appointment cancellation and rescheduling time restrictions.
- Cancelled appointments remain in the appointment history.
- Appointment status changes are recorded in the appointment log.
- Equipment status is updated when an appointment becomes In Progress or Completed.

## Account Feature

- **Registration** – `/register/`. Patients can create an account using the registration form. Public registration creates Patient accounts.
- **Login / Logout** – `/login/` and `/logout/`. Users can log in and securely log out of their accounts.
- **Role-based dashboards** – `/dashboard/`. Users are redirected to the appropriate dashboard based on their assigned role: Patient or Staff.
- **Profile** – `/profile/`. Users can view and manage their own profile information.

## Setup

### Prerequisites

- Python
- Git
- Supabase PostgreSQL database

### Installation

```bash
git clone https://github.com/JasmineSarsaba/RadFlow-Sarsaba-JasmineBlyss-G08.git

cd RadFlow-Sarsaba-JasmineBlyss-G08

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt
```

Create a `.env` file in the project root directory, beside `manage.py`, and configure the required environment variables using your own credentials.

Do not commit or share your `.env` file.

Apply the database migrations:

```bash
python manage.py migrate
```

Create an administrator account if needed:

```bash
python manage.py createsuperuser
```

Run the development server:

```bash
python manage.py runserver
```

Open the application at:

`http://127.0.0.1:8000/`

## Trying the Feature

1. Log in using a Patient account.
2. Open the patient dashboard and select **Book an Appointment**.
3. Choose an available imaging service and time slot.
4. Submit the booking and check the appointment confirmation.
5. Open **My Appointments** to view the booking.
6. Try rescheduling or cancelling an eligible appointment.
7. Log in using a Staff account.
8. Open **Manage Appointments** to view patient appointments and update their statuses.

## Database

RadFlow uses Supabase PostgreSQL for persistent data storage.

The appointment feature includes the following models:

- Modality
- ImagingService
- Equipment
- TimeSlot
- Appointment
- AppointmentLog

Database migrations are maintained in the respective apps' `migrations/` directories.

After pulling new code, run:

```bash
python manage.py migrate
```

## Version Control

The project uses Git and GitHub for version control.

The following branches were used:

- `main` – stable integration branch.
- `develop` – integration branch for completed features.
- `feature/appointment-booking` – appointment booking implementation.
- `feature/appointment-management` – appointment management implementation.

Feature branches were merged into `develop` through pull requests, followed by a pull request from `develop` into `main`.

## Not Yet Implemented

The following planned features are outside the completed PD2 core feature:

- Queue Management
- Waitlist Management
- Notification Management
- Imaging Service Management interface
- Equipment and Time Slot Management interface
- Detailed appointment and equipment audit history beyond the implemented appointment status logs

## Documentation

- [PD2 Completion Report](docs/RadFlow-Sarsaba-JasmineBlyss-G8-PD2.pdf)

## Repository

[RadFlow – GitHub Repository](https://github.com/JasmineSarsaba/RadFlow-Sarsaba-JasmineBlyss-G08)

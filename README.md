# RadFlow

Full-stack Django application using Django templates for the frontend and Supabase PostgreSQL for the database.

## Core Feature: Appointment Booking and Management

Patients can book diagnostic imaging appointments, view their appointments, and manage eligible bookings. Healthcare staff can view appointments and update their statuses.

### Patients

- **Book appointments** – Select an available imaging service and future time slot.
- **My Appointments** – View their own appointment records and current statuses.
- **Reschedule appointments** – Select another available time slot for an eligible appointment.
- **Cancel appointments** – Cancel eligible appointments while following the scheduling rules.

### Healthcare Staff

- **Appointment Management** – View patient appointments, including the imaging service, equipment, schedule, and appointment status.
- **Update Appointment Status** – Update appointments through the supported workflow: Scheduled or Rescheduled → In Progress → Completed. Eligible appointments may also be Cancelled.

### Appointment Statuses

- Scheduled
- Rescheduled
- In Progress
- Completed
- Cancelled

### Database Relationships

- `Modality` 1–* `ImagingService`
- `Modality` 1–* `Equipment`
- `Equipment` 1–* `TimeSlot`
- `User` 1–* `Appointment` as the patient
- `ImagingService` 1–* `Appointment`
- `TimeSlot` 1–* `Appointment`
- `Appointment` 1–* `AppointmentLog`
- `User` 1–* `AppointmentLog` as `changed_by`

A database constraint prevents multiple active appointments from being assigned to the same time slot.

### Business Rules Enforced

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
- Staff cancellation reopens the associated time slot.

## Account Feature

- **Registration** – `/register/`. Patients can create an account using the registration form. Public registration creates Patient accounts.
- **Login / Logout** – `/login/` and `/logout/`. Users can securely log in and log out.
- **Role-Based Dashboards** – `/dashboard/`. Users are redirected to the appropriate dashboard based on their assigned role: Patient or Staff.
- **Profile** – `/profile/`. Users can view and update their own profile information.

## PD3: Hardening and Testing

The PD3 work focuses on improving the reliability, security, validation, and data integrity of the existing core features without introducing new major features.

### Validation and Error Handling

- Server-side form validation for account and appointment operations.
- Business rule validation for appointment booking and management.
- Success and error messages for user operations.
- Custom 404 and 500 error pages.
- Invalid appointment IDs are handled using appropriate object retrieval and access restrictions.

### Security and Access Control

- Login protection for restricted pages.
- Role-based access checks for Patient and Staff operations.
- Patients can only access their own appointment records.
- POST-only handling for sensitive update and cancellation operations.
- CSRF protection for forms.
- Django ORM used for database operations.
- Environment variables used for sensitive configuration.
- `.env` excluded from version control.

### Data Integrity

- Database constraints and model validation for important business rules.
- Foreign key deletion behavior configured to protect related records.
- Database transactions used for appointment operations.
- Redirect-after-POST behavior to prevent duplicate form submissions.
- Related database objects retrieved efficiently using `select_related` where appropriate.

## Automated Tests

RadFlow includes automated Django tests for account management, appointment booking, appointment management, access restrictions, and custom error pages.

The tests cover:

- Patient registration and duplicate email validation.
- Login and logout behavior.
- Role-based dashboard access.
- Profile access and updates.
- Appointment booking and validation.
- Appointment ownership and access restrictions.
- Appointment cancellation and rescheduling.
- Staff appointment management and status updates.
- Custom 404 and 500 error pages.

### Running the Tests

Run the complete test suite using:

```bash
python manage.py test --keepdb
```

The `--keepdb` option preserves the test database between runs, avoiding repeated database creation and deletion.

The latest recorded test result:

- **Total tests:** 26
- **Passed:** 26
- **Failed:** 0
- **Errors:** 0

Django system checks also reported no issues.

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

### Environment Configuration

Create a `.env` file in the project root directory, beside `manage.py`.

Configure the required environment variables using your own credentials:

```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=your-supabase-postgresql-connection-string
```

`DEBUG` and `ALLOWED_HOSTS` are read from `.env`. Keep `DEBUG=True` while developing. To see the custom 404/500 pages, set `DEBUG=False` and keep `ALLOWED_HOSTS` set (for example `localhost,127.0.0.1`); with `DEBUG=False` and no allowed hosts, Django rejects every request.

Do not commit or share your `.env` file. Use `.env.example` as a reference for the required environment variables.

### Database Migration

Apply the database migrations:

```bash
python manage.py migrate
```

### Create an Administrator Account

```bash
python manage.py createsuperuser
```

### Run the Development Server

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

### Account Model

- `CustomUser`

### Appointment Models

- `Modality`
- `ImagingService`
- `Equipment`
- `TimeSlot`
- `Appointment`
- `AppointmentLog`

Database migrations are maintained in the respective apps' `migrations/` directories.

After pulling new code, run:

```bash
python manage.py migrate
```

## Version Control

The project uses Git and GitHub for version control.

The PD3 branching workflow follows these guidelines:

- `main` – stable branch containing the finalized project.
- `develop` – integration branch for completed work.
- `fix/<issue>` – branches for fixing identified issues.
- `hardening/<area>` – branches for improving security, validation, and data integrity.
- `test/<area>` – branches for adding or improving automated tests.

Work branches are created from `develop` and merged through pull requests. Once the PD3 work is complete, `develop` is merged into `main` through a final pull request.

## Not Yet Implemented

The following planned features are outside the completed PD2 and PD3 core scope:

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


## Running Automated Tests

RadFlow includes automated tests for account management, appointment management, access control, and custom error pages.

### Run the test suite

1. Activate the virtual environment.
2. Make sure your `.env` file contains the required database configuration.
3. Run:

```bash
python manage.py test
```

Django will create a test database, execute the automated tests, and display the results in the terminal.

### Run tests for individual applications

```bash
python manage.py test accounts
python manage.py test appointments
python manage.py test config
```

A successful test run should finish with `OK` and report that all tests passed.

### If the test database cannot be created (Supabase)

Django creates a separate `test_...` database for the tests, so the database user must be allowed to create databases.

- Stop `python manage.py runserver` and close any database client connected to the project database, then run `python manage.py test --noinput`.
- Use the **direct** or **session** connection string (port `5432`) in `DATABASE_URL`, not the transaction pooler.
- Alternatively, point `DATABASE_URL` at a local PostgreSQL database while testing.

`python manage.py test --keepdb --noinput` reuses the test database between runs.
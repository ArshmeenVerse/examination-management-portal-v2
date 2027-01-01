# Examination Management Portal V2

A full-stack web-based **Examination Management Portal** developed for the **Modern Application Development II (MAD-II)** course at **IIT Madras** (BS in Data Science and Applications).

The platform centralizes course and examination setup, rubric definition, examiner onboarding and assignment, time-slot scheduling, student slot booking, rubric-based evaluation, result publication, scheduled email notifications, and asynchronous CSV history exports.

---

## Table of Contents

- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [User Roles and Features](#user-roles-and-features)
- [Database Schema](#database-schema)
- [Architecture, Caching, and Background Jobs](#architecture-caching-and-background-jobs)
- [Local Development Setup](#local-development-setup)
- [Default Credentials](#default-credentials)
- [API Endpoints Overview](#api-endpoints-overview)
- [Frontend Routes](#frontend-routes)
- [Academic Information](#academic-information)

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend | Python 3, Flask (`3.1.3`) | REST API server and business logic |
| ORM & Database | Flask-SQLAlchemy (`3.1.1`), SQLAlchemy (`2.1.9`), SQLite | Relational data models and persistence (`emp_v2.db`) |
| Authentication | Flask-JWT-Extended (`4.7.4`), Werkzeug (`3.1.9`) | Stateless JWT auth (24-hour expiry) and password hashing |
| CORS | Flask-CORS (`6.0.5`) | Cross-origin support for Vite (`localhost:5173`, `localhost:5174`) |
| Email | Flask-Mail (`0.10.0`) | SMTP notifications (Gmail SMTP or local Mailpit) |
| Task Queue | Celery (`5.7.0`) | Asynchronous exports and Celery Beat scheduled jobs |
| Cache & Broker | Redis (`8.2.0`) | Celery broker/backend and API response caching |
| Frontend | Vue 3 (`^3.5.44`), Vue Router (`^4.6.5`), Bootstrap (`^5.3.9`), Vite (`^8.3.6`) | Single-page application with role-guarded routes |

---

## Project Structure

```text
mad2-examination-portal-v2/
├── .gitignore
├── README.md
├── requirements.txt
├── backend/
│   ├── app.py                  # Flask app, CORS/JWT/DB/Mail setup, and all REST API routes
│   ├── models.py               # SQLAlchemy ORM models (9 tables)
│   ├── config.py               # Local JWT & SMTP configuration (gitignored; create locally)
│   ├── cache_utils.py          # Redis DB 2 JSON caching helpers & invalidation
│   ├── celery_config.py        # Celery app & Beat schedule (Asia/Kolkata)
│   ├── email_utils.py          # Flask-Mail helper functions
│   └── tasks.py                # Celery tasks (daily reminders, monthly reports, CSV export)
└── frontend/
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── vite.config.js
    ├── public/
    │   └── favicon.svg
    └── src/
        ├── App.vue
        ├── main.js
        ├── style.css
        ├── assets/
        │   └── exam-hero.webp
        ├── router/
        │   └── index.js        # Route definitions and role-based navigation guard
        ├── components/
        │   ├── AdminNavbar.vue
        │   ├── AdminSidebar.vue
        │   ├── ExaminerNavbar.vue
        │   ├── ExaminerSidebar.vue
        │   ├── StudentNavbar.vue
        │   └── StudentSidebar.vue
        └── views/
            ├── Home.vue
            ├── Login.vue
            ├── StudentRegister.vue
            ├── AdminDashboard.vue
            ├── CourseManagement.vue
            ├── ExaminationManagement.vue
            ├── RubricManagement.vue
            ├── ExaminerManagement.vue
            ├── StudentManagement.vue
            ├── SlotManagement.vue
            ├── BookingManagement.vue
            ├── ExaminerDashboard.vue
            ├── ExaminerExaminations.vue
            ├── ExaminerSlots.vue
            ├── ExaminerBookings.vue
            ├── ExaminerEvaluations.vue
            ├── StudentDashboard.vue
            ├── StudentExaminations.vue
            ├── StudentBookings.vue
            ├── StudentResults.vue
            └── StudentProfile.vue
```

---

## User Roles and Features

### Admin
- **Dashboard**: View system-wide totals for courses, examinations, examiners, students, slots, and bookings.
- **Course Management**: Create, update (`Active` / `Inactive`), and delete courses (deletion blocked if examinations exist).
- **Examination Management**: Create, search, edit, and delete examinations (`Viva`, `Practical`, `Project Demo`, `Assessment`) with duration, maximum marks, slot creation window, and booking window.
- **Rubric Management**: Define, edit, and remove evaluation criteria (`criterion_name`, `max_marks`, `weightage`, `description`) per examination within the exam's `max_marks` and 100% total weightage (locked once evaluation begins).
- **Examiner Management**: Create examiner accounts (sends login credentials via SMTP; rolls back creation if email fails), approve `Pending` examiners, deactivate `Approved` examiners, and reactivate `Deactivated` examiners.
- **Examiner Assignment & Timelines**: Assign/reassign approved examiners with slot-conflict checks; open/close `Slot Creation` and `Booking Open` phases; publish results once an exam is `Completed` and all non-cancelled bookings are evaluated.
- **Slot, Booking & Student Oversight**: Reschedule active slots, move active student bookings to alternative available slots, and inspect each student's booking history.

### Examiner
- **Dashboard**: Track assigned examinations, total slots, unique booked students, and pending evaluations on completed slots.
- **Assigned Examinations**: View assigned examinations and mark `Closed` examinations as `Completed` after the booking window closes, all active slots are completed, and all non-cancelled bookings are evaluated.
- **Slot Management**: Create, edit, and delete examination slots during the `Slot Creation` phase (prior to booking start and while no bookings exist), add optional meeting links, and mark past slots as `Completed`.
- **Booked Students & Evaluations**: View booked students and their evaluation status (`Pending` / `Completed`), score students per rubric on completed slots, add remarks (up to 100 characters), and update marks prior to result publication.

### Student
- **Registration & Profile**: Self-register as a student, log in, and update name and email.
- **Dashboard & CSV Export**: View counts of available exams, available slots, upcoming exams, booked slots, and published results; trigger an asynchronous Celery CSV export of examination history and download it once ready (with email notification).
- **Examination Discovery & Booking**: Search and filter `Booking Open` examinations by keyword, course, and exam type; view slot availability and book one slot per examination.
- **Bookings & Cancellation**: Switch between full booking history and upcoming schedule; cancel upcoming bookings up to `slot_booking_end_date`.
- **Published Results**: View published total marks, maximum marks, and examiner remarks.

---

## Database Schema

SQLite (`backend/instance/emp_v2.db`, auto-created on startup) managed by SQLAlchemy in `backend/models.py`:

- **`User`**: `user_id`, `name`, `email`, `password` (hashed), `role` (`Admin`, `Examiner`, `Student`)
- **`ExaminerProfile`**: `examiner_id`, `user_id`, `contact_details`, `status` (`Pending`, `Approved`, `Deactivated`), `department`
- **`Course`**: `course_id`, `course_code`, `course_name`, `description`, `status` (`Active`, `Inactive`)
- **`Examination`**: `exam_id`, `examiner_id`, `course_id`, `exam_name`, `exam_type`, `duration`, `max_marks`, `slot_creation_start_date`, `slot_creation_end_date`, `slot_booking_start_date`, `slot_booking_end_date`, `status` (`Draft`, `Slot Creation`, `Booking Open`, `Closed`, `Completed`)
- **`ExaminationRubric`**: `rubric_id`, `exam_id`, `criterion_name`, `weightage`, `max_marks`, `description`
- **`ExaminationSlot`**: `slot_id`, `exam_id`, `examiner_id`, `date`, `start_time`, `end_time`, `capacity`, `available_seats`, `status` (`Available`, `Full`, `Cancelled`, `Completed`), `meeting_link`
- **`Booking`**: `booking_id`, `student_id`, `slot_id`, `booking_date`, `status` (`Booked`, `Cancelled`, `Completed`)
- **`Evaluation`**: `evaluation_id`, `booking_id`, `examiner_id`, `student_id`, `total_marks`, `remarks`, `evaluation_date`, `status` (`Completed`, `Published`)
- **`EvaluationScore`**: `score_id`, `evaluation_id`, `rubric_id`, `marks_obtained` (unique on `(evaluation_id, rubric_id)`)

---

## Architecture, Caching, and Background Jobs

### Redis Database Allocation

| Redis DB | Purpose | Details |
|---|---|---|
| `0` | Celery Message Broker | `redis://127.0.0.1:6379/0` |
| `1` | Celery Result Backend & Export Ownership | `redis://127.0.0.1:6379/1` (`export_owner:<task_id>`, 24h TTL) |
| `2` | API Response Caching | `redis://127.0.0.1:6379/2` (`emp:*` keys, 30s–60s TTL, cleared on mutations) |

Cached endpoints in `backend/app.py`:
- `GET /api/admin/examinations` (`emp:admin:examinations:<date>`, TTL 60s)
- `GET /api/admin/examinations/<exam_id>/rubrics` (`emp:admin:rubrics:<exam_id>`, TTL 60s)
- `GET /api/admin/slots` (`emp:admin:slots`, TTL 60s)
- `GET /api/student/examinations` (`emp:student:examinations:<date>`, TTL 30s, filtered for future slots)

### Celery Scheduled & Async Tasks (`Asia/Kolkata`)

- **`tasks.daily_exam_reminder`** (Daily at **8:00 AM IST**): Sends each student one consolidated email listing all upcoming active booked examinations, timings, examiner name, and meeting link.
- **`tasks.monthly_exam_report`** (1st day of every month at **8:00 AM IST**): Emails the Admin an HTML summary report of the previous month's completed slots, examinations conducted, participants, completed bookings, pending evaluations, and most active examiners.
- **`tasks.export_exam_history`** (On-demand via `POST /api/student/export`): Exports a student's booking and published marks history to CSV (with formula-injection sanitization) and sends a notification email.

---

## Local Development Setup

### Prerequisites

- Python 3 (tested on Python 3.13)
- Node.js and npm
- Redis (`redis-server`)
- An SMTP server for emails (e.g., **Mailpit** for local testing, or an external SMTP provider like Gmail)

### 1. Install Backend & Frontend Dependencies

From the project root directory:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Install frontend dependencies:

```bash
cd frontend
npm ci
cd ..
```

### 2. Create `backend/config.py` (Required)

`backend/app.py` loads configuration from `backend/config.py`, which is ignored by git in `.gitignore`. Create `backend/config.py` before starting the backend or Celery.

Generate a strong JWT secret key:

```bash
python -c 'import secrets; print(secrets.token_hex(32))'
```

Create `backend/config.py` using one of the mail configurations below:

**Option A — Local testing with Mailpit (`localhost:1025`):**

```python
from datetime import timedelta


class Config:
    JWT_SECRET_KEY = "replace-with-your-generated-secret"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    MAIL_SERVER = "localhost"
    MAIL_PORT = 1025
    MAIL_USE_TLS = False
    MAIL_USE_SSL = False
    MAIL_USERNAME = None
    MAIL_PASSWORD = None
    MAIL_DEFAULT_SENDER = "noreply@emp.local"
```

**Option B — External SMTP (e.g., Gmail SMTP):**

```python
from datetime import timedelta


class Config:
    JWT_SECRET_KEY = "replace-with-your-generated-secret"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = "your-email@example.com"
    MAIL_PASSWORD = "your-app-password"
    MAIL_DEFAULT_SENDER = MAIL_USERNAME
```

### 3. Run the Application Services

Run each service in a separate terminal from the project root:

**Terminal 1 — Redis:**

```bash
redis-server
```

Verify with `redis-cli ping` (expected: `PONG`).

**Terminal 2 — Mailpit (if using Option A for local email testing):**

```bash
mailpit
```

Mailpit UI: `http://localhost:8025` | SMTP: `localhost:1025`.

**Terminal 3 — Flask Backend:**

> Run from inside `backend/` so module imports (`config`, `models`, `tasks`, etc.) and `sqlite:///emp_v2.db` resolve properly (`backend/instance/emp_v2.db`).

```bash
source venv/bin/activate
cd backend
python -m flask --app app run --port 5000
```

Backend API base URL: `http://127.0.0.1:5000`

**Terminal 4 — Celery Worker:**

```bash
source venv/bin/activate
cd backend
export PYTHONPATH="$PWD"
python -m celery -A celery_config.celery_app worker --loglevel=info --pool=solo
```

**Terminal 5 — Celery Beat:**

```bash
source venv/bin/activate
cd backend
export PYTHONPATH="$PWD"
python -m celery -A celery_config.celery_app beat --loglevel=info
```

**Terminal 6 — Vue Frontend:**

```bash
cd frontend
npm run dev
```

Frontend URL: `http://localhost:5173` (CORS also allows `http://localhost:5174`).

### Production Frontend Build

```bash
cd frontend
npm run build
```

---

## Default Credentials

On startup, `backend/app.py` automatically creates the SQLite database and seeds a default Admin account if none exists:

### Admin Login

The initial admin account is created using
ADMIN_EMAIL and ADMIN_PASSWORD configured
in the backend/.env file.

> These credentials are for local academic demonstration only. Examiners are created by the Admin, and Students self-register via `/student/register`.

---

## API Endpoints Overview

### Authentication
- `POST /api/login` — Authenticate Admin, Approved Examiner, or Student (returns JWT token and role)
- `POST /api/student/register` — Register a new Student account

### Admin (`/api/admin/*`)
- `GET /api/admin/dashboard` — Aggregate counts
- `GET`, `POST /api/admin/courses` | `PUT`, `DELETE /api/admin/courses/<course_id>` — Course CRUD
- `GET`, `POST /api/admin/examinations` | `PUT`, `DELETE /api/admin/examinations/<exam_id>` — Examination CRUD
- `PUT /api/admin/examinations/<exam_id>/assign-examiner` — Assign or reassign approved examiner
- `PUT /api/admin/examinations/<exam_id>/timeline` — Open/close slot creation or booking
- `PUT /api/admin/examinations/<exam_id>/publish` — Publish evaluated results
- `GET`, `POST /api/admin/examinations/<exam_id>/rubrics` | `PUT`, `DELETE /api/admin/rubrics/<rubric_id>` — Rubric CRUD
- `GET`, `POST /api/admin/examiners` | `PUT /api/admin/examiners/<examiner_id>/approve` | `PUT /api/admin/examiners/<examiner_id>/deactivate` — Examiner management
- `GET /api/admin/students` | `GET /api/admin/students/<student_id>/history` — Student list & booking history
- `GET /api/admin/slots` | `PUT /api/admin/slots/<slot_id>/reschedule` — Slot listing & rescheduling
- `GET /api/admin/bookings` | `PUT /api/admin/bookings/<booking_id>/reschedule` — Booking listing & rescheduling

### Examiner (`/api/examiner/*`)
- `GET /api/examiner/dashboard` — Examiner stats
- `GET /api/examiner/examinations` | `PUT /api/examiner/examinations/<exam_id>/complete` — View assigned exams & mark completed
- `GET`, `POST /api/examiner/slots` | `PUT`, `DELETE /api/examiner/slots/<slot_id>` | `PUT /api/examiner/slots/<slot_id>/complete` — Manage & complete slots
- `GET /api/examiner/bookings` — View non-cancelled student bookings
- `GET`, `POST /api/examiner/evaluations/<booking_id>` — Retrieve rubric/evaluation details and submit/update marks

### Student (`/api/student/*`)
- `GET /api/student/dashboard` — Student stats
- `GET`, `PUT /api/student/profile` — View and update student profile
- `GET /api/student/examinations` — View `Booking Open` examinations and available/full future slots
- `GET`, `POST /api/student/bookings` | `PUT /api/student/bookings/<booking_id>/cancel` — Book slots, view history/upcoming, and cancel
- `GET /api/student/results` — View published results
- `POST /api/student/export` | `GET /api/student/export/<task_id>` — Start and poll async CSV export

---

## Frontend Routes

| Role / Access | Routes |
|---|---|
| Public | `/`, `/login`, `/student/register` |
| Admin | `/admin/dashboard`, `/admin/courses`, `/admin/examinations`, `/admin/examinations/:exam_id/rubrics`, `/admin/examiners`, `/admin/students`, `/admin/slots`, `/admin/bookings` |
| Examiner | `/examiner/dashboard`, `/examiner/examinations`, `/examiner/slots`, `/examiner/bookings`, `/examiner/evaluations` |
| Student | `/student/dashboard`, `/student/examinations`, `/student/bookings`, `/student/results`, `/student/profile` |

---

## Academic Information

- **Institution**: Indian Institute of Technology Madras
- **Programme**: BS in Data Science and Applications
- **Course**: Modern Application Development II
- **Project**: Examination Management Portal V2

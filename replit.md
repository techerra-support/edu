# Educational Data Analytics System

A full Python Flask web application for tracking student academic performance, risk levels, and providing personalized recommendations.

## Tech Stack
- **Backend**: Python 3 + Flask
- **Database**: PostgreSQL when `DATABASE_URL` is set, otherwise SQLite for local development
- **Auth**: Flask-Login (session-based)
- **Frontend**: Jinja2 HTML templates + plain CSS/JS (no React, no Node)

## Entry Point
- `run.py` — starts the Flask server on `PORT` (default 5000)

## App Structure
```
app/
  __init__.py          # Flask app factory, seeds admin account
  database.py          # SQLAlchemy instance
  models.py            # User, Student, Course, Grade, Attendance, Message
  ml/features.py       # Risk calculation (LOW/MEDIUM/HIGH) + recommendations
  routes/
    auth.py            # Login, Register, Logout
    main.py            # Home redirect based on role
    student.py         # Student dashboard + profile edit
    lecturer.py        # Lecturer course analytics
    admin.py           # Admin dashboard, courses, grades, users, password
    chat.py            # Chat room (JSON API + polling)
  templates/           # Jinja2 HTML templates per role
  static/css/style.css # All CSS styling
run.py                 # Entry point
requirements.txt       # Python dependencies
```

## Roles
- **admin** — Full access: add/delete courses, add grades, manage users, change password
- **lecturer** — View their assigned course analytics and at-risk students
- **student** — View own grades, risk level, recommendations, edit profile

## Default Admin Account
- Email: `favourome27@gmail.com`
- Password: `123456`
(Seeded automatically if missing via `_seed_admin()` in `app/__init__.py`)

## Email / SMTP
- Default sender email: `favourome27@gmail.com`
- SMTP host: `smtp.gmail.com`
- SMTP port: `587`
- Set `SMTP_PASSWORD` as a secret in Render or your local environment. Gmail usually works best with an app password rather than the normal account password.
- The app will use these defaults unless you override `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, or `EMAIL_FROM` in the environment.

## Database Setup
- For shared access across devices, set `DATABASE_URL` to a hosted PostgreSQL connection string.
- If `DATABASE_URL` is not set, the app falls back to `instance/education.db` for local use only.
- On a fresh database, the app auto-seeds a full demo dataset with departments, lecturers, students, courses, shared/general offerings, unit weights, registrations, grades, attendance, and advisor assignments.
- The seeded names and records are synthetic but realistic so you can deploy immediately without manual data entry.
- If you already have an old local database and want the full demo data to appear, set `RESET_AND_SEED_DEMO_DATA=true` once and restart the app.

## Render Deployment
- This repo includes a [`render.yaml`](/c:/Users/hp/Downloads/Education-Analytics(1)/Education-Analytics/render.yaml) Blueprint for deploying the app on Render.
- The Blueprint creates a web service and a PostgreSQL database, then injects `DATABASE_URL` automatically.
- Production starts with `gunicorn run:app --bind 0.0.0.0:$PORT`.

## Render Checklist
1. Create or connect the Render Blueprint from `render.yaml`.
2. Add `SMTP_PASSWORD` as a secret env var.
3. If Gmail blocks the login, replace the normal password with a Gmail app password.
4. Confirm `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, and `EMAIL_FROM` match the defaults in the Blueprint.
5. Deploy, then test one admin-created account email and one student consent email.

## Features
- Login / Register / Logout
- Student dashboard with course performance table and progress bars
- Student profile page (edit name, department, level, password)
- Lecturer dashboard with per-course analytics and at-risk student list
- Admin dashboard with stats, course management, user management
- Add courses (with optional lecturer assignment)
- Add/update grades and attendance per student per course
- Risk engine: computes LOW/MEDIUM/HIGH risk from score + attendance
- Personalized recommendations based on risk level
- Shared course offerings across multiple departments, such as `MAT211` for Computer Science, Cyber Security, and Information Technology
- Course units are seeded by level in the demo data and now influence the student and admin result averages
- Chat rooms (general, study-group, announcements) with 3-second polling
- No demo mode, no mock data

## Workflow
- Name: `Start application`
- Command: `python run.py`
- Port: 5000

# Password Feature Enhancement Plan

## Information Gathered
- **Admin**: Has dedicated `/admin/change-password` route + template (`admin/change_password.html`)
- **Student**: Can change password inside `/student/profile` page
- **Lecturer**: **Completely missing** any password change feature - no route, no template, no nav link
- **All users**: No "Forgot Password" / password reset functionality exists
- Password hashing uses `werkzeug.security.generate_password_hash/check_password_hash`
- Auth is session-based via Flask-Login

## Plan

### Step 1: Lecturer Change Password
- **File**: `app/routes/lecturer.py`
  - Add `lecturer_bp.route('/change-password')` with GET/POST
  - Require current password, validate new password (min 4 chars), confirm match
- **File**: `app/templates/lecturer/change_password.html`
  - Create template matching existing admin change-password UI style
- **File**: `app/templates/base.html`
  - Add "Change Password" nav link for lecturer role

### Step 2: Forgot / Reset Password (All Users)
- **File**: `app/models.py`
  - Add `reset_token` (String 128) and `token_expiry` (DateTime) fields to `User` model
- **File**: `app/routes/auth.py`
  - Add `/forgot-password` route - accepts email, generates secure random token, stores hash + expiry
  - Add `/reset-password/<token>` route - validates token (not expired, matches hash), allows setting new password
- **File**: `app/templates/auth/forgot_password.html`
  - Email input form
- **File**: `app/templates/auth/reset_password.html`
  - New password + confirm form
- **File**: `app/templates/login.html`
  - Add "Forgot password?" link below login form

### Step 3: Database Migration
- Since `User` model gets new columns, existing SQLite DB needs schema update
- Add `_upgrade_schema()` logic in `app/__init__.py` to add `reset_token` and `token_expiry` columns if missing

## Deploy Notes
- Render Blueprint lives in [`render.yaml`](render.yaml)
- Add `SMTP_PASSWORD` as a secret env var on Render
- If Gmail blocks login, use a Gmail app password
- Confirm `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, and `EMAIL_FROM` match the Blueprint defaults
- Test one account creation email and one student consent email after deploy
- If your local database already exists and you want to see the full demo dataset, set `RESET_AND_SEED_DEMO_DATA=true` once before restarting the app
- Demo login password for seeded accounts is `123456`

## Dependent Files
- `app/routes/lecturer.py`
- `app/templates/lecturer/change_password.html` (new)
- `app/templates/base.html`
- `app/models.py`
- `app/routes/auth.py`
- `app/templates/auth/forgot_password.html` (new)
- `app/templates/auth/reset_password.html` (new)
- `app/templates/login.html`
- `app/__init__.py`

## Follow-up Steps
- Run `python run.py` to verify app starts without errors
- Test lecturer change-password flow
- Test forgot-password token generation and reset flow

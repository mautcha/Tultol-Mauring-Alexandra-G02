# Tultol — Indoor Mall Navigation System

**CSIT327 – Information Management 2 (Final Deployed Release — PD4)**  
**Student:** Alexandra Louie C. Mauring (G02)  
**Live Deployment:** https://tultol-mauring-alexandra-g02.onrender.com  
**GitHub Repository:** https://github.com/mautcha/Tultol-Mauring-Alexandra-G02

## Overview
Tultol is a Django-based indoor mall navigation web application for Metro Cebu malls (SM Seaside City Cebu, Ayala Center Cebu, and SM City Cebu). It helps shoppers locate stores, check floor levels and landmark directions, and save favorite stores with personal visit notes, while allowing Mall Admins to manage mall, floor, and store records.

## Test Accounts (Deployed Site)

| Role | Username | Email | Password |
|------|----------|-------|----------|
| **Mall Admin** | `admin` | `admin@tultol.local` | `Admin12345` |
| **Shopper** | `shopper` | `shopper@tultol.local` | `Shopper12345` |

## Implemented Features
- **Standard Account Features (PD1):** Shopper registration, login/logout (username or email, POST-only logout), role-based dashboards (`shopper` and `admin`), user profile view/edit with photo upload, change password, and password reset.
- **Core Feature — Mall Store & Floor Directory + Shopper Saved Stores (PD2):**
  - **Mall Admins (`admin`):** Full CRUD for `Mall`, `Floor`, and `Store` records (unit codes, categories, operating hours, open/closed status, and indoor landmark directions).
  - **Shoppers (`shopper`):** Search and filter stores by keyword, mall, and category; browse malls and floor levels; view detailed landmark directions; and Create/Read/Update/Delete personal **Saved Stores** (`SavedStore`) with visit notes.
- **Hardening & Automated Testing (PD3):**
  - Server-side validation on all forms and models (`MinValueValidator`/`MaxValueValidator`, `RegexValidator`, `MinLengthValidator`, `unique_together`).
  - Access control via `@login_required`, `@role_required`, user-scoped `get_object_or_404(..., user=request.user)`, CSRF tokens, POST-only deletes with confirmations, and `transaction.atomic()` around multi-step saves.
  - Custom `404.html`, `403.html`, and `500.html` pages when `DEBUG=False`.
  - **31 automated Django tests** (16 `accounts`, 3 `dashboard`, 12 `directory`).

## Tech Stack
- **Backend:** Python 3.12 (Render) / 3.15 (local), Django 6.1.3, Gunicorn 27.0.1
- **Static Files:** WhiteNoise 6.12.0 (`CompressedStaticFilesStorage`)
- **Database:** PostgreSQL (Supabase Session Pooler)
- **Media/Images:** Pillow 13.0.0

## Local Setup Steps

1. **Clone the repository and create a virtual environment:**
   ```bash
   git clone https://github.com/mautcha/Tultol-Mauring-Alexandra-G02.git
   cd Tultol-Mauring-Alexandra-G02
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your `SECRET_KEY` and Supabase PostgreSQL connection details (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_PORT`):
   ```bash
   cp .env.example .env
   ```

4. **Apply database migrations and seed demo data:**
   ```bash
   python manage.py migrate
   python manage.py seed_demo_data
   ```

5. **Run the development server:**
   ```bash
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/`.

6. **Run automated tests (uses in-memory SQLite automatically):**
   ```bash
   # Run the full test suite (accounts, dashboard, and directory)
   python manage.py test

   # Run with verbose output
   python manage.py test -v 2

   # Run only the core feature (directory) tests
   python manage.py test directory -v 2
   ```

## Deployment Steps (Render + Supabase)
1. **Database (Supabase):** Created a hosted PostgreSQL database on Supabase and copied the Session Pooler connection parameters (`DB_HOST`, `DB_USER`, `DB_NAME`, `DB_PASSWORD`, `DB_PORT=5432`).
2. **Production Configuration (`deploy/production-settings`):**
   - Added `gunicorn` and `whitenoise` to `requirements.txt`.
   - Configured `DEBUG=False`, environment-driven `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` (auto-reading `RENDER_EXTERNAL_HOSTNAME`), `WhiteNoiseMiddleware`, `STATIC_ROOT`, HTTPS cookie flags, and SSL PostgreSQL connections in `tultol/settings.py`.
   - Created `build.sh` (`pip install -r requirements.txt`, `collectstatic --no-input`, `migrate`, `seed_demo_data`) and `Procfile`.
3. **Hosting (Render):**
   - Created a new **Web Service** on Render connected to the `main` branch of `Tultol-Mauring-Alexandra-G02`.
   - Set **Build Command** to `./build.sh` and **Start Command** to `gunicorn tultol.wsgi:application`.
   - Added environment variables on Render (`DEBUG=False`, `PYTHON_VERSION=3.12.8`, generated `SECRET_KEY`, and Supabase `DB_*` credentials).
   - Deployed and verified live HTTPS access, login for both roles, store directory CRUD, saved stores, and custom 404 handling at https://tultol-mauring-alexandra-g02.onrender.com.

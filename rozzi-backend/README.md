# Rozzi Backend — Django REST Framework API

Django 5.2 + Django REST Framework backend for the **Rozzi** job marketplace platform.  
Configured to be **cloud-provider independent**, **Docker-friendly**, **PostgreSQL-backed**, and **environment-variable driven** (suitable for OCI, AWS, or any Linux container host).

---

## Project Structure

```text
rozzi-backend/
├── backend/
│   ├── settings.py      # Environment-driven Django settings (PostgreSQL / SQLite dev fallback, JWT, CORS, WhiteNoise, STORAGES)
│   ├── urls.py          # /admin/, /api/, /api/payments/
│   ├── wsgi.py          # WSGI entrypoint (Gunicorn)
│   ├── asgi.py          # ASGI entrypoint
│   └── celery.py        # Celery configuration (eager mode by default)
├── core/
│   ├── models.py        # UserProfile, Job, JobApplication, HireRequest, IDCard, ResumeFile, Conversation, Message, Notification, DeviceToken, Follow, Block, Report
│   ├── serializers.py   # Private UserSerializer & public-safe PublicUserSerializer
│   ├── views.py         # REST API endpoints + /api/health/ & /api/health/db/
│   ├── admin.py         # Django Admin + moderation actions
│   ├── management/commands/setup_admin_groups.py
│   └── utils/           # Cloudinary cleanup, moderation, Expo push notifications
├── payments/
│   ├── models.py        # RazorpayPlanMapping, Subscription, PaymentLog
│   ├── services.py      # Razorpay subscription & sync helpers
│   ├── views.py         # Create/Cancel/Detail & Razorpay webhook
│   └── admin.py         # Read-only billing & payment inspection
├── .env.example         # Environment variables template (no real secrets)
├── requirements.txt     # Production & development Python dependencies
└── manage.py
```

---

## Local Setup

### 1. Create and Activate a Virtual Environment

```bash
cd rozzi-backend
python -m venv .venv
```

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

### 2. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` (never commit `.env`):

```bash
cp .env.example .env
```

For quick local development, you can set `DEBUG=True` and omit `DATABASE_URL` to use the local SQLite fallback (`db.sqlite3`), or point `DATABASE_URL` to a local PostgreSQL instance.

### 4. PostgreSQL Setup (Local or Production)

1. Create a PostgreSQL database and user:
   ```sql
   CREATE DATABASE rozzi;
   CREATE USER rozzi_user WITH PASSWORD 'strong_password';
   GRANT ALL PRIVILEGES ON DATABASE rozzi TO rozzi_user;
   ```
2. Set `DATABASE_URL` in `.env`:
   ```env
   DATABASE_URL=postgresql://rozzi_user:strong_password@localhost:5432/rozzi
   ```
   *(For managed PostgreSQL on OCI or AWS RDS, append `?sslmode=require` as required by your provider.)*

### 5. Run Migrations, Collect Static Files & Create Admin

```bash
python manage.py migrate
python manage.py setup_admin_groups
python manage.py createsuperuser
```

For production (`DEBUG=False`), collect static assets for WhiteNoise:

```bash
python manage.py collectstatic --noinput
```

### 6. Run the Server

- **Local Development:**
  ```bash
  python manage.py runserver 0.0.0.0:8000
  ```
- **Production WSGI (Gunicorn):**
  ```bash
  gunicorn backend.wsgi:application --bind 0.0.0.0:8000 --workers 3
  ```

API root: `http://localhost:8000/api/`  
Django Admin: `http://localhost:8000/admin/`

---

## Running Tests & Checks

```bash
python manage.py check
python manage.py test
```

For production-readiness checks (with production env vars loaded):

```bash
python manage.py check --deploy
```

---

## Health Endpoints

| Endpoint | Method | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `/api/health/` | `GET` | Public | Application liveness check. Always returns `200 OK` JSON when Django is running, even if the database is temporarily unreachable. |
| `/api/health/db/` | `GET` | Public | Database readiness check (`SELECT 1`). Returns `200 OK` when connected or `503 Service Unavailable` when disconnected. |

Example:

```bash
curl http://localhost:8000/api/health/
curl http://localhost:8000/api/health/db/
```

---

## Required Production Environment Variables

See `.env.example` for the full list:

- **Core:** `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`
- **Database:** `DATABASE_URL`, `DB_CONN_MAX_AGE`
- **Security (HTTPS behind load balancer/reverse proxy):** `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS`
- **Storage:** `MEDIA_STORAGE_BACKEND` (`cloudinary` / `local` / future `s3`), `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
- **Auth & Payments:** `GOOGLE_WEB_CLIENT_ID`, `GOOGLE_ANDROID_CLIENT_ID`, `GOOGLE_IOS_CLIENT_ID`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_PLAN_SEEKER_29`, `RAZORPAY_PLAN_RECRUITER_99`
- **Optional Cache/Queue:** `REDIS_URL`, `CELERY_TASK_ALWAYS_EAGER`

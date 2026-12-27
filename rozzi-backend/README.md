# Rozzi Backend — Django REST Framework API

Django + Django REST Framework backend for the **Rozzi** job marketplace platform.  
Configured to be **cloud-provider independent**, **Docker-friendly (ARM64 & x86_64)**, **PostgreSQL-backed**, and **environment-variable driven** (suitable for OCI Ampere, AWS, or any Linux container host).

---

## Project Structure

```text
rozzi-backend/
├── backend/
│   ├── settings.py      # Environment-driven Django settings (PostgreSQL / SQLite dev fallback, JWT, CORS, WhiteNoise, STORAGES, Logging)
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
├── Dockerfile           # Python 3.12 slim (ARM64 & AMD64), Gunicorn, WhiteNoise, healthcheck
├── .dockerignore
├── docker-compose.yml   # Django (web) + PostgreSQL 16 (db) + Redis 7 (redis) with persistent storage
├── .env.example         # Environment variables template (no real secrets)
├── requirements.txt     # Production & development Python dependencies
└── manage.py
```

---

## Local Setup (Without Docker)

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

For quick local development without PostgreSQL/Redis, set `DEBUG=True`, omit `DATABASE_URL` (falls back to SQLite `db.sqlite3`), and omit `REDIS_URL` (falls back to `LocMemCache`).

### 4. PostgreSQL Setup (Local or Managed)

1. Create a PostgreSQL database and user (if running PostgreSQL manually):
   ```sql
   CREATE DATABASE rozzi;
   CREATE USER rozzi_user WITH PASSWORD 'strong_password';
   GRANT ALL PRIVILEGES ON DATABASE rozzi TO rozzi_user;
   ```
   > **Note on `pg_trgm`:** Migration `core/0014_enable_trigram_similarity.py` executes `CREATE EXTENSION IF NOT EXISTS pg_trgm;` on PostgreSQL. Ensure the database user has permission to create extensions (or enable `pg_trgm` as a DB admin beforehand on managed PostgreSQL services).
2. Set `DATABASE_URL` in `.env` (append `?sslmode=require` if required by OCI Managed PostgreSQL or AWS RDS).

### 5. Run Migrations, Setup Admin Groups & Create Admin

```bash
python manage.py migrate
python manage.py setup_admin_groups
python manage.py createsuperuser
```

### 6. Run the Server

```bash
python manage.py runserver 0.0.0.0:8000
```

API root: `http://localhost:8000/api/`  
Django Admin: `http://localhost:8000/admin/`

---

## Docker & OCI Deployment (ARM64 / AMD64)

The included `Dockerfile` uses `python:3.12-slim` (multi-arch, natively supporting OCI Ampere ARM64), serves static files with WhiteNoise, runs as a non-root user (`appuser`), and starts Gunicorn (`backend.wsgi:application`).

### 1. Prepare Production `.env` on the Server

```bash
cd rozzi-backend
cp .env.example .env
```

Edit `.env` with production values:
- Generate a strong `SECRET_KEY` (e.g., `python -c "import secrets; print(secrets.token_urlsafe(64))"`).
- Set `DEBUG=False`.
- Set `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` to your domain(s).
- Set strong `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and matching `DATABASE_URL` (use `@db:5432/` for the bundled Compose PostgreSQL, or your managed OCI PostgreSQL endpoint).
- Set your rotated `CLOUDINARY_*`, `RAZORPAY_*`, and `GOOGLE_*` variables.
- If temporarily testing HTTP before attaching TLS/Nginx, set `SECURE_SSL_REDIRECT=False`, `SESSION_COOKIE_SECURE=False`, `CSRF_COOKIE_SECURE=False` (re-enable `True` once HTTPS is active).

### 2. Build and Start Containers

```bash
docker compose up -d --build
```

### 3. Run Database Migrations & Initial Setup

```bash
docker compose exec web python manage.py migrate --noinput
docker compose exec web python manage.py setup_admin_groups
docker compose exec web python manage.py createsuperuser
```

### 4. Verify Health & Logs

```bash
docker compose ps
curl http://localhost:8000/api/health/
curl http://localhost:8000/api/health/db/
docker compose logs -f web
```

### 5. Reverse Proxy (HTTPS)

Terminate TLS in front of port `8000` (using Nginx, Caddy, or an OCI Load Balancer) and forward:
- `Host`
- `X-Forwarded-For`
- `X-Forwarded-Proto: https`

---

## Running Tests & Checks

```bash
python manage.py check
python manage.py test
```

For production security checks (with production `.env` loaded):

```bash
python manage.py check --deploy
```

---

## Health Endpoints

| Endpoint | Method | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `/api/health/` | `GET` | Public | Application liveness check. Always returns `200 OK` JSON when Django is running, even if the database is temporarily unavailable. |
| `/api/health/db/` | `GET` | Public | Database readiness check (`SELECT 1`). Returns `200 OK` when connected or `503 Service Unavailable` when disconnected. |

# Rozzi — Architecture, Product Plan & Developer Guide

> **Parent Entity:** Niratma  
> **Purpose:** Zero-spam, direct job-matching and hiring platform connecting job seekers and recruiters without third-party consultancies.

---

## 1. Repository Structure

```text
Rozzi/
├── rozzi-backend/       # Django 5.2.5 REST API (deployed to Render)
│   ├── backend/         # Project settings, URLs, WSGI/ASGI, Celery app
│   ├── core/            # Auth, users, ID cards, resumes, jobs, applications, hire requests, chat, notifications, moderation, reports
│   ├── payments/        # Razorpay subscriptions, plan mapping, webhook sync, billing logs
│   ├── Procfile         # Render release/start command (migrate + collectstatic + gunicorn)
│   ├── runtime.txt      # Python 3.12.5
│   ├── requirements.txt # Production Python dependencies
│   └── .env.example     # Required environment variables template
├── rozzi-app/           # Expo SDK 54 / React Native 0.81.5 mobile app (EAS Build)
│   ├── app/             # Expo Router file-based screens & (tabs)
│   ├── components/      # Reusable UI components (ProfilePicture, CachedImage, ErrorBoundary, ShareBottomSheet, etc.)
│   ├── contexts/        # AuthContext, ChatContext, NotificationContext, ThemeContext
│   ├── utils/           # api.ts (Axios + JWT refresh), env.ts, connectivity.ts, subscription.ts, notificationService.ts
│   ├── android/         # Native Android project (Expo prebuild output)
│   ├── app.json         # Expo app manifest (owner: setunajobs, package/bundleId: com.niratma.rozzi)
│   └── eas.json         # EAS Build profiles (development, preview, production)
└── web/                 # Static marketing landing page + legal docs (deployed to Vercel)
    ├── index.html
    ├── privacy-policy.html
    └── vercel.json
```

---

## 2. System Architecture & Data Flow

```text
  [Mobile App (Expo / RN)]
     │
     ├── Auth: Google Sign-In SDK (@react-native-google-signin/google-signin)
     │         -> POST /api/auth/google/ (verifies Google ID token audience)
     │         -> Returns SimpleJWT access (60m) + refresh (1d, rotated & blacklisted)
     │
     ├── API Client (utils/api.ts): Axios + AsyncStorage tokens
     │         -> Dev (__DEV__): Auto-detects Metro LAN IP or scans local port 8000
     │         -> Prod (!__DEV__): Uses https://rozzi-backend.onrender.com/api
     │
     ├── Payments: SubscriptionScreen -> POST /api/payments/create-subscription/
     │         -> Opens Razorpay Checkout in react-native-webview (supports UPI deep links)
     │         -> Razorpay Webhook POST /api/payments/webhook/ + self-healing sync on GET /api/me/
     │
     ├── Media: Profile/ID photos -> POST /api/upload-profile-photo/ & /api/upload-photo/
     │         -> Skin-tone moderation check -> Cloudinary (auto-cleaned on delete/update)
     │         -> Resumes: stored as Google Drive links (ResumeFile.file_url)
     │
     └── Push Notifications: expo-notifications -> POST /api/notifications/register-device/
               -> Django post_save signals (Message / Notification)
               -> Celery task (send_push_notification_task; eager mode by default)
               -> Expo Push API (https://exp.host/--/api/v2/push/send)
```

---

## 3. Backend (`rozzi-backend`)

### 3.1 Core Data Models (`core/models.py`)
- **`UserProfile`** (`OneToOne` with `User`, auto-created via `post_save` signal):
  - `bio`, `skills` (`JSONField`), `profile_picture` (`CloudinaryField`), `google_id`, `google_email`, `last_username_change` (15-day cooldown).
  - Subscription state: `subscription_plan` (`free` | `seeker_29` | `recruiter_99`), `is_premium`, `subscription_active`.
  - Daily application quota (resets at 12:00 AM IST): `daily_applications_count`, `last_application_reset`.
- **`Job`**:
  - Supports two post types via `post_type`: `'hire'` (job opening) and `'looking'` (candidate seeking work).
  - Fields: `title`, `description`, `salary_min`, `salary_max`, `job_type`, `category`, `sector`, `experience_level`, `deadline`, `shift_timing`, `state`, `city`, `address`, `pincode`, `skills`, `custom_fields`, `gender_preference`, `requires_resume_url`, `status` (`Open` | `Closed` | `Draft`), `is_remote`, `applicants_count`.
- **`IDCard`**: Digital candidate/user ID card (`photo`, `name`, `gender`, `date_of_birth`, `nationality`, `address`, `phone_number`, `skills`, `is_primary`). Auto-deletes Cloudinary photo on `post_delete`.
- **`ResumeFile`**: Stores Google Drive resume links (`file_name`, `file_url`, `is_default`).
- **`JobApplication`**: Candidate application to a `'hire'` post (`unique_together: ['job', 'user']`, statuses: `Pending`, `Under Review`, `Shortlisted`, `Accepted`, `Rejected`, plus `id_card`, `resume`, `resume_url`, `custom_field_answers`).
- **`HireRequest`**: Recruiter outreach to a `'looking'` post (`unique_together: ['job', 'requester']`, statuses: `Pending`, `Accepted`, `Rejected`, `Withdrawn`).
- **`Follow` & `Block`**: Social graph and mutual visibility/messaging blocks.
- **`Conversation` & `Message`**: 1-on-1 messaging; `Message.save()` runs `censor_text()` (English + Hinglish + leetspeak profanity filter).
- **`Notification` & `DeviceToken`**: In-app notification feed and Expo push token registry (`ExponentPushToken[...]`).
- **`Report`**: Moderation queue for reporting `user`, `job`, or `message` (`pending`, `reviewing`, `resolved`, `dismissed`).

### 3.2 Payments & Subscription Tiers (`payments/` & `UserProfile`)
| Plan | Price | Active `'hire'` Posts | Active `'looking'` Posts | Daily Applications | Recruiter Bulk Features |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `free` | ₹0/mo | 1 | 1 | 3 / day (IST reset) | Single select only |
| `seeker_29` | ₹29/mo | 1 | 3 | Unlimited | Single select only |
| `recruiter_99` | ₹99/mo | Unlimited | 3 | Unlimited | Multi-select hire/shortlist, bulk resume download |

- **Security invariant:** `subscription_plan`, `is_premium`, and `subscription_active` are **never** user-writable via `/api/me/`. They are updated only by `RazorpayWebhookView` (`/api/payments/webhook/`) and `check_and_sync_subscription()` (`payments/services.py`).
- **Cancellation behavior:** `CancelSubscriptionView` cancels on Razorpay with `cancel_at_cycle_end=1`, keeping `is_premium=True` locally until `current_end` while setting `subscription_active=False` (no auto-renewal).

### 3.3 Privacy & Serializer Boundaries (`core/serializers.py`)
- **`UserSerializer`**: Full private user payload (includes `email`, `id_cards`, `resume_files`, quotas). **Only** returned for the authenticated user (`/api/auth/google/`, `/api/auth/set-username/`, `/api/me/`).
- **`PublicUserSerializer`**: Public-safe fields (`id`, `username`, `first_name`, `last_name`, `full_name`, `profile_picture`, `profile.bio`, `profile.skills`). Used on `UserProfileDetailView`, `UserSearchView`, and `JobSerializer`.

### 3.4 Search, Caching, Storage & Background Tasks
- **Database:** PostgreSQL in production (`DATABASE_URL` via `dj-database-url`); falls back to SQLite only when `DEBUG=True` and `DATABASE_URL` points to `localhost`/`127.0.0.1`. Migration `0014_enable_trigram_similarity.py` enables `pg_trgm` on PostgreSQL for `TrigramSimilarity` job search.
- **Caching:** Redis via `REDIS_URL` in production, `LocMemCache` in local dev. `JobListCreateView` uses generational cache versioning (`jobs_cache_version`), incremented on `Job` `post_save`/`post_delete`.
- **Storage (Django 5.2 `STORAGES`):** Media uses `cloudinary_storage.storage.MediaCloudinaryStorage` when `CLOUDINARY_*` env vars are set; production static files use WhiteNoise (`CompressedManifestStaticFilesStorage`).
- **Celery:** Configured in `backend/celery.py` with `CELERY_TASK_ALWAYS_EAGER=True` by default so push notifications run inline on free/single-dyno hosting without a separate worker.

---

## 4. Mobile App (`rozzi-app`)

### 4.1 Providers & Navigation (`app/_layout.tsx`)
Provider hierarchy:
`GestureHandlerRootView` -> `SafeAreaProvider` -> `AppThemeProvider` -> `ThemeProvider` -> `ErrorBoundary` -> `AuthProvider` -> `AuthGate` -> `ChatProvider` -> `NotificationProvider` -> `Stack`.

- **`AuthGate`**: Blocks protected routes until `AuthContext` resolves cached session + background `/api/me/` verification, redirecting unauthenticated users to `/login`.
- **Key Routes:**
  - `(tabs)/index` (Home feed), `(tabs)/post` (Create hire/looking post), `(tabs)/explore`, `(tabs)/inbox`
  - `login`, `choose-username`, `my-profile`, `user-profile`, `find-users`
  - `job-details`, `job-application`, `job-seeking`, `applied-jobs`, `posted-jobs`, `resume`
  - `conversations`, `chat`, `notifications`
  - `subscription`, `settings`, `blocked-users`, `permissions`, `faqs`, `contact-support`, `report-bug`, `terms-of-service`, `privacy-policy`

### 4.2 Chat & Real-Time Updates (`contexts/ChatContext.tsx`)
- Uses REST polling (no WebSockets): refreshes conversation list every `15s` while authenticated, and polls active conversation messages every `5s` with optimistic UI (`pending: true`) and an in-memory `Map` cache.

### 4.3 Environment & Connectivity (`utils/env.ts`, `utils/connectivity.ts`)
- In `__DEV__`, auto-detects the Metro bundler host IP via `Constants.expoConfig.hostUri` and tests `/api/health/`.
- In production (`!__DEV__`) or when `USE_LIVE_BACKEND_IN_DEV = true`, bypasses local IP scanning and connects directly to `https://rozzi-backend.onrender.com/api`.

---

## 5. Web Presence (`web/`)
- Hosted on Vercel with `cleanUrls: true` (`web/vercel.json`).
- `rozzi-app/app/login.tsx` links to `https://rozzi.vercel.app/privacy-policy`.
- `web/index.html` is the landing page (Android download CTAs must be updated once the Play Store listing or APK URL is live).

---

## 6. Deployment Plan & Environment Checklist

1. **Backend (Render)**
   - Provision PostgreSQL database (and optional Redis).
   - Set environment variables from `rozzi-backend/.env.example` (`DEBUG=False`, strong `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `CLOUDINARY_*`, `RAZORPAY_*`, `GOOGLE_*_CLIENT_ID`).
   - Build/Start uses `Procfile`: `migrate --no-input && collectstatic --no-input && gunicorn backend.wsgi:application --bind 0.0.0.0:$PORT`.
   - Configure Razorpay Dashboard webhook pointing to `https://<your-backend-host>/api/payments/webhook/` with `RAZORPAY_WEBHOOK_SECRET`.
2. **Web (Vercel)**
   - Deploy `web/` directory and update download buttons in `web/index.html` from `#` to the Play Store / release link.
3. **Mobile App (EAS Build)**
   - Configure Firebase (`google-services.json` + FCM v1 credentials in EAS) for Android push notifications.
   - Verify Google OAuth SHA-1 fingerprints in Google Cloud Console for EAS release keystore.
   - Run `eas build --platform android --profile production` (and `ios` once Apple Developer + `GOOGLE_IOS_CLIENT_ID` are configured).

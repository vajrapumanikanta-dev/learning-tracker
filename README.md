# Learning Tracker

A personal web application for tracking progress through a 36-week AI Engineer / Agentic AI Engineer learning roadmap.

## Technology

- Frontend: React, Vite, Tailwind CSS, React Router, Recharts, Axios, Lucide React
- Backend: Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- Database: PostgreSQL

## Progressive Web App

The frontend is an installable Progressive Web App (PWA): browsers can install
it as an app-like window, and its cached app shell opens while offline. The
service worker caches versioned frontend assets only. API requests use
network-only handling; learning records and API responses are not stored for
offline use. An offline notice explains that data and changes require a
connection. When a new build is deployed, the service worker updates the
application automatically.
The frontend package manifest pins Workbox's build-time `glob` dependency to
patched version 14.0.2; the override is scoped to the PWA build dependency.

### Install on Windows 10/11

Run the app at `http://localhost:8081` on the same Windows computer, then open
it in Microsoft Edge or a supported Chromium browser. Select **Install app**
when the in-app button appears, or use the browser's **Install this site as an
app** option. After installation, launch Learning Tracker from the Start menu;
the browser controls the installed app window.

### Install on Android

On an Android device, open the deployed app URL in Chrome and choose **Install
app** or **Add to Home screen** from Chrome's menu. The in-app install button
appears only when the browser supports its native installation prompt.

The current Docker deployment binds only to `127.0.0.1:8081` on the host. It is
for this computer only: `localhost` on another device refers to that device,
not the Windows PC, and the application is not exposed to the LAN. Android
installation from another device is therefore not supported by this local
setup. A future deployment must be deliberately made accessible over HTTPS
with a valid certificate; do not make the unauthenticated application public
or LAN-accessible without separately addressing access security.

## Prerequisites

- Node.js and npm
- Python 3.14 (or a compatible Python version)
- PostgreSQL

## Local setup

### Frontend

From the project root:

```powershell
Set-Location frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Vite prints the local URL when the development server starts. Set
`VITE_API_BASE_URL` in `frontend\.env` if the backend uses another URL; the
default is `http://localhost:8000/api/v1`. The frontend checks `GET /health`
and displays the actual API connection status in the top navigation.

The frontend includes responsive navigation, a database-backed dashboard,
roadmap management, daily study tracking, revisions, assignments, a calendar,
learning analytics, and in-app reminders. Projects and other not-yet-implemented
areas remain placeholders.

Run frontend checks from `frontend`:

```powershell
npm run lint
npm run build
```

### Backend environment

From the project root:

```powershell
py -3.14 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements-dev.txt
Copy-Item .env.example .env
```

Edit `.env` locally and replace `POSTGRES_PASSWORD` with your PostgreSQL password. The URL is composed with SQLAlchemy's URL builder so reserved characters in the password are escaped correctly. Never commit `.env` or paste its contents into chat. It is ignored by Git.

On Windows, set `POSTGRES_LIB_DIR` to PostgreSQL's `bin` directory in the
project-root `.env`. The backend registers this directory with Python before
loading psycopg; the example uses the standard PostgreSQL 19 installation path.
The PostgreSQL 19 server is still required for the local database.
The development requirements include Pytest and HTTPX; the production
`backend\requirements.txt` contains only runtime packages.

### Authentication setup

The application has one administrator account and no public registration.
After applying database migrations, initialize the account interactively:

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
backend\.venv\Scripts\python.exe -m app.auth.bootstrap
```

The command prompts for a username and password without echoing the password.
Passwords must be at least 12 characters and are hashed with Argon2id. To
rotate the password, run the same command with `--reset-password`; existing
sessions are revoked. Never pass a password as a command-line argument or put
it in an environment file.

Browser sessions use an opaque, database-backed cookie with a 12-hour absolute
expiry, `HttpOnly`, `SameSite=Lax`, and `Secure` in production. Mutating API
requests require a session-bound CSRF token and an allowed origin. Login
attempts are limited to five per client address per 15 minutes in the
single-backend process. Health and readiness endpoints remain public for service
monitoring; learning APIs require authentication.

Database configuration is loaded from the project-root `.env`. See [DATABASE_DESIGN.md](./DATABASE_DESIGN.md) for table and relationship details. Run Alembic from the project root:

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

Run backend tests from the project root:

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
backend\.venv\Scripts\python.exe -m pytest backend\tests
```

### Run the API

From the project root, with the project environment and PostgreSQL library path configured as above:

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The versioned API is under `/api/v1`. `GET /api/v1/health` checks that the API process is responsive; `GET /api/v1/ready` also checks the PostgreSQL connection. Swagger UI is available at `/docs`, with the OpenAPI schema at `/openapi.json`.

### Production configuration

`APP_ENV` accepts `development` or `production`. Production mode disables
Swagger, ReDoc, and the OpenAPI endpoint, and enables trusted-host validation.
`FRONTEND_ORIGIN` and `TRUSTED_HOSTS` accept comma-separated, explicit values;
wildcard origins and hosts are rejected. The root
[.env.production.example](./.env.production.example) is a local-container
configuration template only. Replace its password placeholder before use and
keep the actual environment file private. The Docker startup applies Alembic
migrations; then initialize the single administrator using the interactive
bootstrap command documented in [DEPLOYMENT.md](./DEPLOYMENT.md). Production
cookies are marked `Secure`; the current localhost deployment remains
loopback-only and is not suitable for access from another device. Configure
HTTPS before any remote access, and do not expose the application publicly as
part of this setup.

### Local Docker deployment

Docker Desktop instructions and PowerShell commands are in
[DEPLOYMENT.md](./DEPLOYMENT.md). The Compose stack binds only the frontend to
`127.0.0.1:8080` by default; configure `FRONTEND_PORT` and `FRONTEND_ORIGIN`
together if that port is unavailable. The API and PostgreSQL have no
host-published ports.

Database backup and restore instructions for both local PostgreSQL and Docker
are in [BACKUP_AND_RECOVERY.md](./BACKUP_AND_RECOVERY.md).

### Cloud deployment compatibility

The project includes configuration for a possible Cloudflare Pages frontend,
Render Docker backend, and Supabase PostgreSQL database. These changes do not
deploy the application or alter local Docker settings. See
[DEPLOYMENT.md](./DEPLOYMENT.md) for the required provider configuration.

Cloudflare Pages builds the Vite app from `frontend` with `npm run build` and
publishes `dist`. Set the build-time variable `VITE_API_BASE_URL=/api/v1`.
Requests stay same-origin and are routed by the Pages Function in
`frontend/functions/api/v1/[[path]].js`; configure its server-side
`BACKEND_ORIGIN` to the Render HTTPS origin. Do not use a `VITE_` prefix for
that backend setting.

Render should build from the repository root using `backend/Dockerfile`.
Configure `APP_ENV=production`, `FRONTEND_ORIGIN`, and `TRUSTED_HOSTS`, and
store the Supabase Session Pooler URL in the Render `DATABASE_URL` secret.
Use the SQLAlchemy Psycopg 3 form
`postgresql+psycopg://<USER>:<URL_ENCODED_PASSWORD>@<POOLER_HOST>:5432/<DATABASE>?sslmode=require`;
copy the host and username from Supabase's Connect dialog rather than
constructing them. Never put a real URL or password in this repository.

The Pages proxy keeps browser requests on one origin so the production
`SameSite=Lax` session cookie, CSRF checks, and credentialed Axios requests
work together without depending on third-party cookies. API responses remain
network-only in the PWA service worker and are not cached by the proxy.

Free hosting is best-effort, not always-on: Render Free services can spin down
after inactivity and Supabase Free projects can pause after low activity.
Render does not offer a Mumbai region; expect cross-region database latency.
Back up Supabase data independently before migrations and periodically
afterward, protect the backup off-site, and test restoring it. The local
procedures in [BACKUP_AND_RECOVERY.md](./BACKUP_AND_RECOVERY.md) do not create
or schedule cloud backups.

### Dashboard data

`GET /api/v1/dashboard/summary` returns the dashboard overview, current phase,
topic-based phase and subject progress, all-time actual study hours, today's
planned/actual time, weekly and monthly study statistics, recent activity, and
upcoming assignments and revisions. The dashboard fetches this aggregate
response from the configured API base URL.

Syllabus progress uses completed topics only; study time is calculated
separately from recorded session minutes. Weekly statistics cover Monday
through Sunday, monthly statistics cover the current calendar month, and
upcoming work includes items due today or later. Empty database results appear
as zero values and empty states; no sample learning records are created.

### Learning management

The versioned API provides CRUD endpoints for phases, weeks, subjects, topics,
subtopics, and learning resources. Collection endpoints support search,
filters, and bounded pagination. Parent relationships are validated, duplicate
and constraint conflicts return HTTP 409, and deletes are blocked when linked
learning history or child records would be lost.

The frontend provides an expandable phase/week roadmap, phase and subject
details, searchable subject/topic lists, topic detail pages, and reusable
create/edit and delete-confirmation dialogs. Phase and subject progress comes
from the dashboard summary endpoint, so completion continues to use the
existing completed-topic calculation. No roadmap data is seeded.

### Daily study tracking

Study sessions can be recorded manually or saved from the optional timer.
`/api/v1/study-sessions` supports `GET` and `POST`;
`/api/v1/study-sessions/{session_id}` supports `GET`, `PATCH`, and `DELETE`.
`GET /api/v1/study-sessions/today` returns today's records, and
`GET /api/v1/study-sessions/summary?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`
returns date-range totals. The collection endpoint supports pagination,
title/notes search, date, subject, topic, activity, and difficulty filters, and
recent/oldest/duration sorting.

The timer keeps its active state in browser storage and uses an
`Idempotency-Key` header when saving, so a retry does not create another
session. Actual and planned study minutes remain separate from topic-based
syllabus progress. Migration `8e6e1d7f0a31` adds session details and timer
idempotency; its downgrade refuses to discard `research` or `other` activity
types until those records are changed.

### Revisions, assignments, calendar, and analytics

Revisions are managed at `/revisions` and assignments at `/assignments`.
Both support paginated filtering/search, detail pages, create/edit/delete
flows, and due/upcoming/completed views. Revision status and assignment
completion remain independent of topic completion. Assignment due dates cannot
precede assigned dates, minute values cannot be negative, and optional topics
must belong to the selected subject.

The versioned API provides:

- `/api/v1/revisions`: `GET` list/filter, `POST` create, `GET /{id}`,
  `PATCH /{id}`, `DELETE /{id}`, and `GET /summary`.
- `/api/v1/assignments`: matching CRUD/list methods and `GET /summary`.
- `/api/v1/calendar/events?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`:
  returns existing study sessions, scheduled revisions, and assignment
  deadlines in the requested date range (maximum 367 days).
- `/api/v1/analytics?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`: returns
  saved-session time summaries, daily and weekly/monthly series, subject
  completion, and activity-type totals (maximum 366 days).
- `/api/v1/notifications`: synchronizes and returns persisted in-app reminders,
  with read, read-all, and dismiss actions.

The Calendar page provides month, week, and day views using the three existing
record types; it does not create a duplicate event table. Analytics uses saved
study-session durations and topic completion as separate measures. Daily
average divides actual minutes by all calendar days in the selected range.
An active study day has at least one session with positive actual minutes.
Current streak counts consecutive active dates ending today; longest streak is
the longest consecutive run in the selected range. Weekly consistency is
active days divided by calendar days in the selected range. Subject progress
is completed topics divided by all topics for that subject.

In-app reminders are generated on demand when the notification API is read,
for pending revisions and nonterminal assignments due within seven days or
already overdue. The top-bar panel refreshes every five minutes and supports
mark-read and dismiss. No email, push, background worker, or external
notification service is configured. No sample records are seeded.

## Current status

Stages 3 through 9 are implemented: the PostgreSQL schema is migrated, the
FastAPI foundation and React frontend are ready, the dashboard and roadmap are
database-backed, daily study tracking is available, and revisions, assignments,
calendar, analytics, and in-app reminders are implemented. The database is
left without sample roadmap, study, assignment, or revision records.

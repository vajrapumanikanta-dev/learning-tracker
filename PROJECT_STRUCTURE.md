# Project Structure

```text
learning-tracker/
├── frontend/
│   ├── Dockerfile              # Multi-stage production build
│   ├── .env.example             # Vite API base URL
│   ├── functions/
│   │   └── api/v1/[[path]].js  # Cloudflare Pages same-origin API proxy
│   ├── public/
│   │   ├── favicon.svg
│   │   ├── pwa-192x192.png
│   │   └── pwa-512x512.png     # Also maskable
│   ├── nginx.conf               # SPA hosting and API reverse proxy
│   ├── index.html
│   ├── vite.config.js           # Vite, React, Tailwind and PWA configuration
│   └── src/
│       ├── api/
│       │   ├── client.js        # Axios configuration and health request
│       │   ├── auth.js          # Login, session, CSRF and logout requests
│       │   ├── dashboard.js     # Dashboard summary request
│       │   ├── roadmap.js       # CRUD clients for roadmap entities
│       │   ├── studySessions.js # Study-session CRUD and summaries
│       │   ├── workModules.js   # Assignment and revision CRUD
│       │   ├── calendar.js      # Calendar event range request
│       │   ├── analytics.js     # Learning analytics query
│       │   └── notifications.js # In-app reminder actions
│       ├── components/
│       │   ├── AppLayout.jsx
│       │   ├── PwaControls.jsx  # Install button and offline status
│       │   └── ...              # Reusable UI, forms and dialogs
│       ├── data/                # Navigation and study-session options
│       ├── hooks/               # Dashboard, API health and learning data hooks
│       ├── pages/
│       │   ├── DashboardPage.jsx
│       │   ├── RoadmapPages.jsx
│       │   ├── SubjectPages.jsx
│       │   ├── TopicPages.jsx
│       │   ├── StudySessionsPages.jsx # Daily study, timer, history and details
│       │   ├── Stage9WorkPages.jsx # Revision/assignment CRUD and details
│       │   ├── Stage9CalendarPage.jsx # Month/week/day calendar views
│       │   ├── Stage9AnalyticsPage.jsx # Study and syllabus charts
│       │   ├── LearningManagementShared.jsx
│       │   ├── LearningManagementUtils.js
│       │   └── PlaceholderPage.jsx # Remaining product areas
│       ├── App.jsx              # React Router configuration
│       ├── index.css            # Global styles and responsive design
│       └── main.jsx             # App entry point and service worker registration
│   ├── tests/
│   │   └── pages-api-proxy.test.js # Proxy forwarding and cache policy tests
├── backend/
│   ├── app/
│   │   ├── auth/                # Argon2id, DB sessions, CSRF and bootstrap CLI
│   │   ├── api/v1/              # Health, dashboard and learning CRUD routers
│   │   │   ├── dashboard.py
│   │   │   ├── roadmap.py
│   │   │   ├── study_sessions.py # Study-session endpoints
│   │   │   ├── work_modules.py # Revision and assignment CRUD
│   │   │   ├── calendar.py      # Existing-record calendar aggregation
│   │   │   ├── analytics.py     # Database-backed analytics
│   │   │   └── notifications.py # In-app reminders
│   │   ├── core/
│   │   │   ├── config.py        # Environment-based settings
│   │   │   ├── exceptions.py    # Standard API error responses
│   │   │   └── logging.py       # Structured JSON logging
│   │   ├── database/
│   │   │   ├── base.py          # Declarative base and shared columns
│   │   │   └── session.py       # SQLAlchemy engine and session dependency
│   │   ├── models/
│   │   │   ├── roadmap.py       # Phases, weeks, subjects and topics
│   │   │   ├── learning.py      # Sessions, revisions, resources, notifications
│   │   │   └── work.py          # Assignments and projects
│   │   ├── schemas/             # Shared, health, dashboard and CRUD schemas
│   │   │   ├── dashboard.py
│   │   │   ├── roadmap.py
│   │   │   ├── study_sessions.py
│   │   │   ├── work_modules.py
│   │   │   ├── calendar.py
│   │   │   ├── analytics.py
│   │   │   └── notifications.py
│   │   ├── services/
│   │   │   ├── dashboard.py     # Dashboard queries and calculations
│   │   │   ├── roadmap.py       # Validation, CRUD and delete guards
│   │   │   ├── study_sessions.py # Session CRUD, validation and summaries
│   │   │   ├── work_modules.py # Assignment/revision services
│   │   │   ├── calendar.py      # Calendar event aggregation
│   │   │   ├── analytics.py     # Study-time and topic calculations
│   │   │   └── notifications.py # Reminder synchronization and actions
│   │   ├── repositories/
│   │   │   └── learning.py      # Shared pagination and persistence helpers
│   │   └── main.py              # FastAPI application factory and lifespan
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/            # Initial schema and feature migrations
│   ├── tests/                   # Database, API, dashboard and module tests
│   ├── Dockerfile               # Render PORT support and startup migrations
│   ├── alembic.ini
│   ├── requirements.txt         # Runtime dependencies
│   └── requirements-dev.txt    # Runtime plus test dependencies
├── BACKUP_AND_RECOVERY.md
├── DEPLOYMENT.md
├── DEVELOPMENT_LOG.md
├── README.md
├── docker-compose.yml
├── .dockerignore
├── .env.example
├── .env.production.example
├── .gitignore
└── DATABASE_DESIGN.md
```

The frontend separates API access, reusable components, navigation data,
hooks, and routed pages. The backend dashboard, roadmap, study, assignment,
revision, calendar, analytics, and notification routes delegate queries and
business rules to service modules. Topic completion drives syllabus progress;
saved session minutes independently drive study-time statistics. Calendar
events reuse existing records; reminders are persisted in the notifications
table and synchronized on API reads. The roadmap APIs refuse deletes that
would discard linked learning records.

The Compose deployment runs PostgreSQL and the API on a private network and
publishes the frontend only on a loopback host port. Runtime and test
dependencies are separated. Deployment and PostgreSQL backup/restore
procedures are documented in the root runbooks; local backup files are ignored
by Git and Docker build contexts.

Cloudflare Pages serves the static Vite build and routes only `/api/v1/*`
through its server-side Function to the Render backend. The backend origin is
configured as the Pages Function's `BACKEND_ORIGIN`, not a frontend variable.
The frontend uses `VITE_API_BASE_URL=/api/v1`; the service worker retains
network-only API behavior. The Render Docker build uses the repository root as
context so its `backend/...` Dockerfile copy paths remain valid.

The frontend PWA precaches the application shell and static build assets.
API requests are network-only, the offline shell displays a connectivity
notice, and new service-worker builds activate automatically. Native install
prompts appear only when supported by the browser and while the app is not
already installed.

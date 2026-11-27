# Local Docker Deployment

This Compose setup targets Docker Desktop on Windows and is intentionally
localhost-only. The React frontend is published at `http://localhost:8080`;
the API and PostgreSQL have no host-published ports. The frontend container
proxies `/api/v1` to the backend on a private Compose network.

The application requires a single administrator login and has no public
registration. Keep this deployment loopback-only; authentication does not make
the current HTTP deployment suitable for LAN or public access.

## Prerequisites

- Docker Desktop installed and running with Linux containers enabled.
- The project root `.env.production` file, created from the tracked example.

## Configure secrets

From the project root:

```powershell
Copy-Item .env.production.example .env.production
```

Edit `.env.production` locally. Replace `POSTGRES_PASSWORD` with a unique
64-character hexadecimal secret from a password manager. This avoids
interpolation and parsing surprises in the Compose environment file. Keep
`.env.production` private; it is excluded by `.gitignore` and `.dockerignore`.
Do not put credentials in command arguments, commit them, or paste them into
logs. The default frontend port is `8080`; if the host cannot bind it, change
both `FRONTEND_PORT` and `FRONTEND_ORIGIN` to the same available loopback port.

The Compose file uses the explicit `--env-file .env.production` argument so it
does not accidentally consume the development `.env`.

## Build and start

From the project root:

```powershell
docker info
docker compose --env-file .env.production config --quiet
docker compose --env-file .env.production up --build -d
docker compose --env-file .env.production ps
```

If `docker info` cannot reach the engine, start Docker Desktop and wait until
the engine reports ready. Compose waits for PostgreSQL and backend health checks.
The backend applies Alembic migrations before starting Uvicorn.

Open `http://localhost:8080`. In production mode, Swagger, ReDoc, and the
OpenAPI endpoint are disabled.

## Initialize authentication

After the backend is healthy and migrations have completed, create the sole
administrator interactively:

```powershell
docker compose --env-file .env.production exec -it backend python -m app.auth.bootstrap
```

The prompt does not echo the password. Use at least 12 characters. The password
is stored only as an Argon2id hash; no default account or public registration is
created. To reset it and revoke all active sessions, run:

```powershell
docker compose --env-file .env.production exec -it backend python -m app.auth.bootstrap --reset-password
```

The browser session uses a 12-hour, `HttpOnly`, `SameSite=Lax` cookie with the
`Secure` attribute in production, plus CSRF-token and allowed-origin checks for
state-changing API requests. Login is limited to five attempts per client
address per 15 minutes in the single backend process. No password, session
token, or CSRF token should be copied into logs or command arguments.

The current deployment remains bound to localhost over HTTP. Modern browsers
allow secure cookies on localhost, but this does not encrypt traffic for remote
devices. Access from Windows/Android devices over a network requires a
deliberately configured HTTPS deployment; this task does not expose the app or
configure cloud hosting.

## Common operations

```powershell
# Follow service logs
docker compose --env-file .env.production logs -f frontend backend db

# Restart services
docker compose --env-file .env.production restart

# Apply updated backend environment variables (restart alone retains old values)
docker compose --env-file .env.production up -d --no-deps --force-recreate backend

# Stop services without deleting containers or data
docker compose --env-file .env.production stop

# Stop and remove containers and network; the named database volume remains
docker compose --env-file .env.production down

# Rebuild and restart after code or dependency changes
docker compose --env-file .env.production up --build -d

# Apply migrations explicitly
docker compose --env-file .env.production run --rm backend alembic -c backend/alembic.ini upgrade head
```

Do not use `docker compose down --volumes` unless you intentionally want to
delete the database volume. The PostgreSQL 19 image stores data in the named
`learning_tracker_data` volume mounted at `/var/lib/postgresql`.

The PostgreSQL image uses `POSTGRES_USER` and `POSTGRES_PASSWORD` only when it
initializes an empty data directory. Changing these variables does not change
the role credentials in an existing volume. If role rotation is required, use
an authenticated PostgreSQL administrator session (for example, psql's
interactive `\password` command), then recreate the backend so it reads the
updated environment. The `pg_isready` health check confirms server availability;
it does not verify that application credentials authenticate.

## Network and data notes

- Only `127.0.0.1:8080` is published on the Windows host.
- PostgreSQL has no published host port and is reachable only by the backend on
  the private Compose network. The frontend joins that private network to
  proxy API requests and an ingress network for its loopback-only host binding.
- The frontend uses same-origin `/api/v1` requests, proxied by Nginx.
- `APP_ENV=production` disables API schema/docs routes and applies trusted-host
  validation.
- The Compose database is separate from the existing Windows PostgreSQL service
  and uses a separate named volume; it does not import the local database.

See [BACKUP_AND_RECOVERY.md](./BACKUP_AND_RECOVERY.md) for database backup and
restore procedures.

## Optional cloud deployment compatibility

This section documents a compatible deployment configuration. It does not
deploy the project, run migrations, or change the local Compose stack.

### Render Docker service

Create a **Free Web Service** using the Docker runtime. Use the repository root
as the service root (leave **Root Directory** empty), set **Dockerfile Path**
to `backend/Dockerfile`, and use the repository root as the Docker build
context. The Dockerfile copies `backend/...` paths, so using `backend` as the
root directory makes those files unavailable to the build.

The container binds Uvicorn to `0.0.0.0` and uses Render's injected `PORT`
(default `10000`; the image defaults to `8000` for local use). The container
startup runs `alembic -c backend/alembic.ini upgrade head` before Uvicorn; a
migration failure prevents the server from starting. The local Compose service
continues to override the image command with its existing port-8000 startup.
Render Free does not support a pre-deploy command or shell access, so migration
and administrator setup must account for those limits.

Configure these variables in the Render service settings:

| Variable | Required | Configuration |
| --- | --- | --- |
| `APP_ENV` | Yes | Set to `production`. |
| `DATABASE_URL` | Yes, for the recommended database setup | Store the Supabase Session Pooler URL as a secret. Use the format below. |
| `FRONTEND_ORIGIN` | Yes | Exact Pages origin, such as `https://<project>.pages.dev`, with no path or trailing slash. Add any custom frontend origin as a comma-separated origin. |
| `TRUSTED_HOSTS` | Yes | Exact hostname(s) received by the backend, such as `<service>.onrender.com`; comma-separated, without scheme or port. |
| `PORT` | Platform-provided | Render supplies this. The Docker image reads it; do not put a real port value into source configuration. |

If `DATABASE_URL` is not set, settings require all five `POSTGRES_HOST`,
`POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD`
variables instead. Do not use the local Compose host value `db` for a remote
database. `DATABASE_URL` takes precedence when both forms are present.

### Supabase PostgreSQL

In the Supabase dashboard, use **Connect → Session Pooler** and copy that
project's host, username, port, and database name. The expected SQLAlchemy
Psycopg 3 URL shape is:

```text
postgresql+psycopg://<POOLER_USER>:<URL_ENCODED_PASSWORD>@<POOLER_HOST>:5432/<DATABASE>?sslmode=require
```

The shared Session Pooler uses port `5432`; its hostname and username are
project-specific and must come from the dashboard. Percent-encode reserved
characters in the password. Store the complete value only in Render's
`DATABASE_URL` secret setting. Do not paste it into source files, command
arguments, documentation, build variables, or logs.

Render's environment variables are separate from the local `.env` and
`.env.production` files. Only configure the Supabase URL in the Render service;
never run a cloud migration with the local database URL. The migration chain
initializes the schema without seeding learning records, but review and back up
any non-empty target database before upgrading it.

### Cloudflare Pages frontend and same-origin API proxy

Create a Pages project from the repository with:

- **Root directory:** `frontend`
- **Build command:** `npm run build`
- **Build output directory:** `dist`
- **Build environment variable:** `VITE_API_BASE_URL=/api/v1`

The frontend's `VITE_API_BASE_URL` is public build-time configuration; it must
not contain credentials. The Pages Function at
`functions/api/v1/[[path]].js` proxies only `/api/v1/*` to Render. Configure
the Pages **server-side** environment variable `BACKEND_ORIGIN` as the Render
HTTPS origin (origin only, with no path). Do not rename it to `VITE_BACKEND_ORIGIN`
or expose it to frontend code.

The proxy preserves the request method, path, query, body, `Cookie`, `Origin`,
and `X-CSRF-Token`; it forwards upstream `Set-Cookie` headers separately and
marks upstream fetches and responses `no-store`. The browser continues to call
the same-origin `/api/v1` URL. Keep `FRONTEND_ORIGIN` set to the Pages origin
because the backend validates the forwarded Origin for CSRF. Set
`TRUSTED_HOSTS` to the Render hostname seen by the backend.

Do not point the browser directly at the Render hostname for this cookie
authentication setup. Pages and `onrender.com` are cross-site: CORS and
Axios `withCredentials` alone do not make a `SameSite=Lax` cookie available
to cross-site API requests. Changing it to `SameSite=None` still depends on
browser third-party-cookie behavior. The same-origin proxy preserves the
existing `Secure`, `HttpOnly`, `SameSite=Lax` cookie and CSRF design.

The PWA continues to use network-only handling for `/api/v1/`; static app
assets may be cached, but authenticated API responses must not be cached.
Pages Functions are invoked for matching routes, so keep the function route
limited to the API paths.

### Cloud administrator initialization and operations

The application still has no public registration or HTTP bootstrap endpoint.
After the schema is initialized, run the existing interactive bootstrap
utility from a trusted one-off environment that can reach Supabase, with the
Supabase `DATABASE_URL` supplied privately to that process. The tool prompts
for the username and password without echoing the password and stores only an
Argon2id hash. Do not add a public bootstrap route or place the connection URL
in a command argument or repository. Render Free has no remote shell, so this
step must not assume the local Docker `exec` command is available on Render.
Password resets use the same utility's `--reset-password` option and revoke
existing sessions.

### Free-tier and backup limitations

Render Free web services can spin down after 15 minutes without inbound
traffic and take time to start again. Supabase Free projects may pause after
low activity; both providers have usage and resource limits. These tiers are
not an always-on availability guarantee. Render's available regions do not
include Mumbai; choose the nearest available region and expect cross-region
latency to Supabase Mumbai.

Take a protected Supabase backup before the initial migration and maintain
regular off-site backups afterward. Keep database URLs and backups private,
and test restores into a separate disposable database. Do not treat the
existing local backup guide as a cloud backup schedule; see
[BACKUP_AND_RECOVERY.md](./BACKUP_AND_RECOVERY.md) for local procedures.


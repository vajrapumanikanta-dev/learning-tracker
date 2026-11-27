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


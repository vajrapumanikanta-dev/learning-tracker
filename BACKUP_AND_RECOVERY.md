# Database Backup and Recovery

This runbook covers the local PostgreSQL 19 database and the PostgreSQL 19
database in the Docker Compose deployment. It uses PostgreSQL's custom archive
format, which is restored with `pg_restore`.

Backups contain learning records and must be treated as sensitive. Store them
outside source control and the Docker build context, protect them with
appropriate disk encryption and access controls, and keep an additional copy
separate from the machine. The repository ignores `backups/`, `*.dump`, and
`*.backup`; `.dockerignore` also excludes backup files. Never put passwords in
commands, scripts, or backup filenames.

The Compose database volume is persistent storage, not a backup. Do not use
`docker compose down --volumes` as a routine stop command; it deletes the
database volume. No scheduled or off-site backup job is configured by this
project.

## Back up the Docker Compose database

Run these commands from the project root with Docker Desktop running and
`.env.production` configured. The database password is read inside the
container and is not placed in the command line.

```powershell
$backupDirectory = Join-Path (Get-Location) 'backups'
New-Item -ItemType Directory -Force -Path $backupDirectory | Out-Null
$backupFile = Join-Path $backupDirectory ("learning_tracker_{0}.dump" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))

docker compose --env-file .env.production exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner --no-acl > /tmp/learning_tracker.dump'
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL backup failed.' }

docker compose --env-file .env.production cp db:/tmp/learning_tracker.dump $backupFile
if ($LASTEXITCODE -ne 0) { throw 'Copying the PostgreSQL backup failed.' }

docker compose --env-file .env.production exec -T db rm -f /tmp/learning_tracker.dump
if ($LASTEXITCODE -ne 0) { throw 'Removing the temporary container backup failed.' }

Get-Item $backupFile | Select-Object FullName, Length
Get-FileHash -Algorithm SHA256 $backupFile
```

Copy the resulting archive and its recorded SHA-256 checksum to protected
storage separate from this machine. Do not treat a file left only in the
project's ignored `backups/` directory as a recovery plan.

## Restore-test a Docker backup

Test every backup in a new, disposable database before relying on it. These
commands do not overwrite the live `learning_tracker` database. Set
`$backupFile` to the archive to test.

```powershell
$backupFile = (Resolve-Path '.\backups\learning_tracker_YYYYMMDD_HHMMSS.dump').Path
$restoreDb = 'learning_tracker_restore_' + [guid]::NewGuid().ToString('N')

docker compose --env-file .env.production cp $backupFile db:/tmp/learning_tracker_restore.dump
if ($LASTEXITCODE -ne 0) { throw 'Copying the restore-test archive failed.' }

docker compose --env-file .env.production exec -T db createdb -U learning_tracker $restoreDb
if ($LASTEXITCODE -ne 0) { throw 'Creating the disposable restore database failed.' }

docker compose --env-file .env.production exec -T db pg_restore --exit-on-error --no-owner --no-acl -U learning_tracker -d $restoreDb /tmp/learning_tracker_restore.dump
if ($LASTEXITCODE -ne 0) { throw 'Restoring the archive failed; preserve the archive and inspect the error.' }

docker compose --env-file .env.production exec -T db psql -U learning_tracker -d $restoreDb -v ON_ERROR_STOP=1 -c 'SELECT version_num FROM alembic_version;'
docker compose --env-file .env.production exec -T db psql -U learning_tracker -d $restoreDb -v ON_ERROR_STOP=1 -c "SELECT (SELECT count(*) FROM phases) AS phases, (SELECT count(*) FROM subjects) AS subjects, (SELECT count(*) FROM topics) AS topics, (SELECT count(*) FROM study_sessions) AS study_sessions;"

# Run this only for the unique disposable database created above.
docker compose --env-file .env.production exec -T db dropdb --if-exists -U learning_tracker $restoreDb
docker compose --env-file .env.production exec -T db rm -f /tmp/learning_tracker_restore.dump
```

Confirm the restored Alembic revision is the expected head and compare
application table/record counts with the source database. Keep the backup if
any restore or verification step fails. Do not drop or recreate the live
database as part of a restore test.

## Back up the Windows PostgreSQL installation

The existing Windows PostgreSQL 19 installation is separate from the Compose
database. In PowerShell, use its installed command-line tools and let
`pg_dump` prompt for the local PostgreSQL password:

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\19\bin'
$backupDirectory = Join-Path (Get-Location) 'backups'
New-Item -ItemType Directory -Force -Path $backupDirectory | Out-Null
$backupFile = Join-Path $backupDirectory ("learning_tracker_{0}.dump" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))

& "$pgBin\pg_dump.exe" --format=custom --no-owner --no-acl --host localhost --port 5432 --username postgres --dbname learning_tracker --file $backupFile
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL backup failed.' }

Get-Item $backupFile | Select-Object FullName, Length
Get-FileHash -Algorithm SHA256 $backupFile
```

## Restore-test a Windows PostgreSQL backup

Restore to a new disposable database first. This example uses a unique name;
it does not modify `learning_tracker`.

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\19\bin'
$backupFile = (Resolve-Path '.\backups\learning_tracker_YYYYMMDD_HHMMSS.dump').Path
$restoreDb = 'learning_tracker_restore_' + [guid]::NewGuid().ToString('N')

& "$pgBin\createdb.exe" --host localhost --port 5432 --username postgres $restoreDb
if ($LASTEXITCODE -ne 0) { throw 'Creating the disposable restore database failed.' }

& "$pgBin\pg_restore.exe" --exit-on-error --no-owner --no-acl --host localhost --port 5432 --username postgres --dbname $restoreDb $backupFile
if ($LASTEXITCODE -ne 0) { throw 'Restore failed; preserve the archive and inspect the error.' }

& "$pgBin\psql.exe" --host localhost --port 5432 --username postgres --dbname $restoreDb --set ON_ERROR_STOP=1 --command 'SELECT version_num FROM alembic_version;'
& "$pgBin\psql.exe" --host localhost --port 5432 --username postgres --dbname $restoreDb --set ON_ERROR_STOP=1 --command 'SELECT (SELECT count(*) FROM phases) AS phases, (SELECT count(*) FROM subjects) AS subjects, (SELECT count(*) FROM topics) AS topics, (SELECT count(*) FROM study_sessions) AS study_sessions;'

# Run this only for the unique disposable database created above.
& "$pgBin\dropdb.exe" --host localhost --port 5432 --username postgres $restoreDb
```

The PostgreSQL tools prompt for authentication; do not put the password in a
PowerShell command, environment variable, or checked-in file. A production
recovery must be an explicitly planned operation: stop application writes,
preserve the current database, restore to a separate database, verify its
schema and records, and only then coordinate any cutover.

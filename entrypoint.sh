#!/bin/sh
set -eu

log() {
  echo "[entrypoint] $*"
}

require_var() {
  var_name="$1"
  var_value="$2"

  if [ -z "$var_value" ]; then
    log "Missing required environment variable: $var_name"
    exit 1
  fi
}

wait_for_postgres() {
  require_var "POSTGRES_DB" "${POSTGRES_DB:-}"
  require_var "POSTGRES_USER" "${POSTGRES_USER:-}"
  require_var "POSTGRES_PASSWORD" "${POSTGRES_PASSWORD:-}"
  require_var "POSTGRES_HOST" "${POSTGRES_HOST:-}"
  require_var "POSTGRES_PORT" "${POSTGRES_PORT:-}"

  log "Waiting for PostgreSQL at ${POSTGRES_HOST}:${POSTGRES_PORT}..."
  python - <<'PY'
import os
import time

import psycopg

dsn = (
    f"dbname={os.environ['POSTGRES_DB']} "
    f"user={os.environ['POSTGRES_USER']} "
    f"password={os.environ['POSTGRES_PASSWORD']} "
    f"host={os.environ['POSTGRES_HOST']} "
    f"port={os.environ['POSTGRES_PORT']}"
)

for attempt in range(30):
    try:
        with psycopg.connect(dsn):
            print("[entrypoint] PostgreSQL is ready")
            break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit("[entrypoint] Could not connect to PostgreSQL after 30 seconds")
PY
}

if [ -n "${POSTGRES_DB:-}" ]; then
  wait_for_postgres
fi

log "Running migrations..."
python manage.py migrate --noinput

log "Starting Gunicorn..."
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3

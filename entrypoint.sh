#!/usr/bin/env bash
set -euo pipefail

host="${POSTGRES_HOST:-db}"
port="${POSTGRES_PORT:-5432}"
user="${POSTGRES_USER:-postgres}"
db="${POSTGRES_DB:-org_catalog}"

echo "Waiting for database at $host:$port..."

attempt=0
max_attempts=60

while ! pg_isready -h "$host" -p "$port" -U "$user" >/dev/null 2>&1; do
  attempt=$((attempt+1))
  if [ $attempt -ge $max_attempts ]; then
    echo "Database did not become available in time."
    exit 1
  fi
  sleep 1
done

echo "Database is available, running alembic migrations..."
alembic upgrade head

echo "Migrations applied. Starting FastAPI (uvicorn)..."
uvicorn app.main:app --host 0.0.0.0 --port 8000
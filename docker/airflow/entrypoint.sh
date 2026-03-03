#!/bin/bash
set -e

# Wait for Postgres to be ready
until pg_isready -h "${POSTGRES_HOST:-postgres}" -U "${POSTGRES_USER:-airflow}"; do
  echo "Waiting for postgres..."
  sleep 2
done

exec airflow "$@"

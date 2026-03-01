#!/usr/bin/env bash
set -euo pipefail

: "${SUPERSET_ADMIN_USER:?SUPERSET_ADMIN_USER is required}"
: "${SUPERSET_ADMIN_PASSWORD:?SUPERSET_ADMIN_PASSWORD is required}"
: "${SUPERSET_ADMIN_EMAIL:?SUPERSET_ADMIN_EMAIL is required}"

SUPERSET_ADMIN_FIRSTNAME="${SUPERSET_ADMIN_FIRSTNAME:-admin}"
SUPERSET_ADMIN_LASTNAME="${SUPERSET_ADMIN_LASTNAME:-admin}"
SUPERSET_RUN_HOST="${SUPERSET_RUN_HOST:-0.0.0.0}"
SUPERSET_RUN_PORT="${SUPERSET_RUN_PORT:-8088}"

superset db upgrade
superset fab create-admin \
  --username "${SUPERSET_ADMIN_USER}" \
  --firstname "${SUPERSET_ADMIN_FIRSTNAME}" \
  --lastname "${SUPERSET_ADMIN_LASTNAME}" \
  --email "${SUPERSET_ADMIN_EMAIL}" \
  --password "${SUPERSET_ADMIN_PASSWORD}" || true
superset init
superset run -h "${SUPERSET_RUN_HOST}" -p "${SUPERSET_RUN_PORT}"

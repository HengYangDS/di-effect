#!/usr/bin/env bash
set -euo pipefail

: "${DOLPHINDB_URL:?DOLPHINDB_URL is required}"
: "${DOLPHINDB_USER:?DOLPHINDB_USER is required}"
: "${DOLPHINDB_NEW_PASSWORD:?DOLPHINDB_NEW_PASSWORD is required}"

pip install --no-cache-dir dolphindb
python /opt/di-effect/tools/dolphindb/scripts/bootstrap_admin.py

#!/usr/bin/env bash
set -euo pipefail

DBT_DOCS_HOST="${DBT_DOCS_HOST:-0.0.0.0}"
DBT_DOCS_PORT="${DBT_DOCS_PORT:-8085}"

dbt seed --full-refresh
dbt run
dbt docs generate
dbt docs serve --host "${DBT_DOCS_HOST}" --port "${DBT_DOCS_PORT}"

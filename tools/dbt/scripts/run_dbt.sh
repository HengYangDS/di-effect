#!/usr/bin/env bash
set -euo pipefail

: "${DBT_DOCS_HOST:?DBT_DOCS_HOST is required}"
: "${DBT_DOCS_PORT:?DBT_DOCS_PORT is required}"

dbt seed --full-refresh
dbt run
dbt docs generate
dbt docs serve --host "${DBT_DOCS_HOST}" --port "${DBT_DOCS_PORT}"

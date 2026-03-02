#!/usr/bin/env bash
set -euo pipefail

DEFAULT_BIND_HOST="${DI_EFFECT_DEFAULT_BIND_HOST:-0.0.0.0}"
DEFAULT_PORT="${DI_EFFECT_DEFAULT_PORT:-8085}"
DBT_DOCS_HOST="${DBT_DOCS_HOST:-$DEFAULT_BIND_HOST}"
DBT_DOCS_PORT="${DBT_DOCS_PORT:-$DEFAULT_PORT}"

dbt seed --full-refresh
dbt run
dbt docs generate
dbt docs serve --host "${DBT_DOCS_HOST}" --port "${DBT_DOCS_PORT}"

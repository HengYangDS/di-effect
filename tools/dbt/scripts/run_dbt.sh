#!/usr/bin/env bash
set -euo pipefail

: "${DBT_DOCS_HOST:?DBT_DOCS_HOST is required}"
: "${DBT_DOCS_PORT:?DBT_DOCS_PORT is required}"
: "${DBT_BOOTSTRAP_PACKAGES?DBT_BOOTSTRAP_PACKAGES must be set (blank allowed)}"

if [[ -n "${DBT_BOOTSTRAP_PACKAGES// }" ]]; then
  read -r -a dbt_packages <<< "${DBT_BOOTSTRAP_PACKAGES}"
  pip install --no-cache-dir "${dbt_packages[@]}"
fi

dbt seed --full-refresh
dbt run
dbt docs generate
dbt docs serve --host "${DBT_DOCS_HOST}" --port "${DBT_DOCS_PORT}"

#!/usr/bin/env bash
set -euo pipefail

: "${AIRFLOW_ADMIN_USER:?AIRFLOW_ADMIN_USER is required}"
: "${AIRFLOW_ADMIN_PASSWORD:?AIRFLOW_ADMIN_PASSWORD is required}"
: "${AIRFLOW_ADMIN_EMAIL:?AIRFLOW_ADMIN_EMAIL is required}"

AIRFLOW_ADMIN_FIRSTNAME="${AIRFLOW_ADMIN_FIRSTNAME:-admin}"
AIRFLOW_ADMIN_LASTNAME="${AIRFLOW_ADMIN_LASTNAME:-admin}"
AIRFLOW_BOOTSTRAP_PACKAGES="${AIRFLOW_BOOTSTRAP_PACKAGES:-apache-airflow-providers-fab psycopg2-binary pymysql pandas dolphindb faker tomli attrs pyrsistent pluggy lazy-object-proxy cachetools croniter graphlib-backport}"
REPO_ROOT="${DI_EFFECT_REPO:-/opt/airflow/di-effect}"

PY_PATH="${REPO_ROOT}"
for path in "${REPO_ROOT}"/packages/*/src; do
  [[ -d "${path}" ]] && PY_PATH="${PY_PATH}:${path}"
done
if [[ -n "${PYTHONPATH:-}" ]]; then
  export PYTHONPATH="${PY_PATH}:${PYTHONPATH}"
else
  export PYTHONPATH="${PY_PATH}"
fi

if [[ -n "${AIRFLOW_BOOTSTRAP_PACKAGES// }" ]]; then
  read -r -a airflow_packages <<< "${AIRFLOW_BOOTSTRAP_PACKAGES}"
  pip install --no-cache-dir "${airflow_packages[@]}"
fi

airflow db migrate
airflow users create \
  --username "${AIRFLOW_ADMIN_USER}" \
  --password "${AIRFLOW_ADMIN_PASSWORD}" \
  --firstname "${AIRFLOW_ADMIN_FIRSTNAME}" \
  --lastname "${AIRFLOW_ADMIN_LASTNAME}" \
  --role Admin \
  --email "${AIRFLOW_ADMIN_EMAIL}" || true

airflow scheduler &
airflow dag-processor &
exec airflow api-server

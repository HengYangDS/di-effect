#!/usr/bin/env bash
set -euo pipefail

PREFECT_WORKER_DELAY="${PREFECT_WORKER_DELAY:-10}"
PREFECT_WORK_POOL_NAME="${PREFECT_WORK_POOL_NAME:-default}"
PREFECT_BOOTSTRAP_PACKAGES="${PREFECT_BOOTSTRAP_PACKAGES:-attrs cachetools lazy-object-proxy packaging pluggy pyrsistent typing-extensions}"
REPO_ROOT="${DI_EFFECT_REPO:-/opt/prefect/di-effect}"

PY_PATH="${REPO_ROOT}"
for path in "${REPO_ROOT}"/packages/*/src; do
  [[ -d "${path}" ]] && PY_PATH="${PY_PATH}:${path}"
done
if [[ -n "${PYTHONPATH:-}" ]]; then
  export PYTHONPATH="${PY_PATH}:${PYTHONPATH}"
else
  export PYTHONPATH="${PY_PATH}"
fi

sleep "${PREFECT_WORKER_DELAY}"
if [[ -n "${PREFECT_BOOTSTRAP_PACKAGES// }" ]]; then
  read -r -a prefect_packages <<< "${PREFECT_BOOTSTRAP_PACKAGES}"
  pip install --no-cache-dir "${prefect_packages[@]}"
fi
prefect work-pool create --type process "${PREFECT_WORK_POOL_NAME}" || true
prefect worker start -p "${PREFECT_WORK_POOL_NAME}"

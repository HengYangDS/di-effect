#!/usr/bin/env bash
set -euo pipefail

: "${PREFECT_WORKER_DELAY:?PREFECT_WORKER_DELAY is required}"
: "${PREFECT_WORK_POOL_NAME:?PREFECT_WORK_POOL_NAME is required}"
: "${PREFECT_BOOTSTRAP_PACKAGES?PREFECT_BOOTSTRAP_PACKAGES must be set (blank allowed)}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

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

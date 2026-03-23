#!/usr/bin/env bash
set -euo pipefail

: "${PREFECT_SERVER_HOST:?PREFECT_SERVER_HOST is required}"
: "${PREFECT_SERVER_PORT:?PREFECT_SERVER_PORT is required}"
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

if [[ -n "${PREFECT_BOOTSTRAP_PACKAGES// }" ]]; then
  read -r -a prefect_packages <<< "${PREFECT_BOOTSTRAP_PACKAGES}"
  pip install --no-cache-dir "${prefect_packages[@]}"
fi
prefect server start --host "${PREFECT_SERVER_HOST}" --port "${PREFECT_SERVER_PORT}"

#!/usr/bin/env bash
set -euo pipefail

: "${DATA_MAP_HOST:?DATA_MAP_HOST is required}"
: "${DATA_MAP_PORT:?DATA_MAP_PORT is required}"
: "${DATA_MAP_BOOTSTRAP_PACKAGES?DATA_MAP_BOOTSTRAP_PACKAGES must be set (blank allowed)}"

DATA_MAP_HOST="${DATA_MAP_HOST}"
DATA_MAP_PORT="${DATA_MAP_PORT}"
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

if [[ -n "${DATA_MAP_BOOTSTRAP_PACKAGES// }" ]]; then
  read -r -a data_map_packages <<< "${DATA_MAP_BOOTSTRAP_PACKAGES}"
  pip install --no-cache-dir fastapi uvicorn "${data_map_packages[@]}"
else
  pip install --no-cache-dir fastapi uvicorn
fi
python scripts/generate_snapshot.py
uvicorn app:app --host "${DATA_MAP_HOST}" --port "${DATA_MAP_PORT}"

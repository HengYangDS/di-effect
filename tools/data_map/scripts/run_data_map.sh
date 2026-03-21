#!/usr/bin/env bash
set -euo pipefail

DEFAULT_BIND_HOST="${DI_EFFECT_DEFAULT_BIND_HOST:-0.0.0.0}"
DEFAULT_PORT="${DI_EFFECT_DEFAULT_PORT:-8000}"
DATA_MAP_HOST="${DATA_MAP_HOST:-$DEFAULT_BIND_HOST}"
DATA_MAP_PORT="${DATA_MAP_PORT:-$DEFAULT_PORT}"
DATA_MAP_BOOTSTRAP_PACKAGES="${DATA_MAP_BOOTSTRAP_PACKAGES:-attrs cachetools lazy-object-proxy packaging pluggy pyrsistent typing-extensions}"
REPO_ROOT="/opt/di-effect"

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

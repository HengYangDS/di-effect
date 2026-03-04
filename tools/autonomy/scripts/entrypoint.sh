#!/usr/bin/env bash
set -euo pipefail

ROOT="${AUTONOMY_REPO_ROOT:-/workspace}"
cd "${ROOT}"

PY_PATH="${ROOT}"
for path in "${ROOT}"/packages/*/src; do
  if [ -d "${path}" ]; then
    PY_PATH="${PY_PATH}:${path}"
  fi
done

if [ -n "${PYTHONPATH:-}" ]; then
  export PYTHONPATH="${PY_PATH}:${PYTHONPATH}"
else
  export PYTHONPATH="${PY_PATH}"
fi

export PYTHONPYCACHEPREFIX="${PYTHONPYCACHEPREFIX:-${ROOT}/var/cache/pycache}"
mkdir -p \
  "${ROOT}/var/cache/pycache" \
  "${ROOT}/var/tools/autonomy/logs" \
  "${ROOT}/var/tools/autonomy/locks" \
  "${ROOT}/var/tools/autonomy/runtime" \
  "${ROOT}/var/artifacts/autonomy"

exec "$@"

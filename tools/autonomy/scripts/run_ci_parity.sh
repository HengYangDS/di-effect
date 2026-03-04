#!/usr/bin/env bash
set -euo pipefail

ROOT="${AUTONOMY_REPO_ROOT:-/workspace}"
cd "${ROOT}"

MODE="${1:-fast}"
if command -v just >/dev/null 2>&1; then
  if [ "${MODE}" = "full" ]; then
    exec just ci
  fi
  exec just ci-fast
fi

if [ "${MODE}" = "full" ]; then
  exec python -m scripts.run.run_ci_pipeline --mode full
fi

exec python -m scripts.run.run_ci_pipeline --mode fast

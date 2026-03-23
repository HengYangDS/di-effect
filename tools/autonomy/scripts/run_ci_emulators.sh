#!/usr/bin/env bash
set -euo pipefail

: "${AUTONOMY_REPO_ROOT:?AUTONOMY_REPO_ROOT is required}"

ROOT="${AUTONOMY_REPO_ROOT}"
cd "${ROOT}"

MODE="${1:-check}"
shift || true

exec python -m scripts.run.run_ci_emulators --mode "${MODE}" "$@"

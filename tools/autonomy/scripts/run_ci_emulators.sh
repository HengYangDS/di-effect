#!/usr/bin/env bash
set -euo pipefail

ROOT="${AUTONOMY_REPO_ROOT:-/workspace}"
cd "${ROOT}"

MODE="${1:-check}"
shift || true

exec python -m scripts.run.run_ci_emulators --mode "${MODE}" "$@"

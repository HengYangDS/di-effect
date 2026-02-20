#!/bin/sh
set -e

ROOT="/opt/dagster/di-effect"
PY_PATH="$ROOT"

for path in "$ROOT"/packages/*/src; do
  if [ -d "$path" ]; then
    PY_PATH="$PY_PATH:$path"
  fi
done

export PYTHONPATH="$PY_PATH"

exec "$@"

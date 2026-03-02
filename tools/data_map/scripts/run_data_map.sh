#!/usr/bin/env bash
set -euo pipefail

DEFAULT_BIND_HOST="${DI_EFFECT_DEFAULT_BIND_HOST:-0.0.0.0}"
DEFAULT_PORT="${DI_EFFECT_DEFAULT_PORT:-8000}"
DATA_MAP_HOST="${DATA_MAP_HOST:-$DEFAULT_BIND_HOST}"
DATA_MAP_PORT="${DATA_MAP_PORT:-$DEFAULT_PORT}"

pip install --no-cache-dir fastapi uvicorn
python scripts/generate_snapshot.py
uvicorn app:app --host "${DATA_MAP_HOST}" --port "${DATA_MAP_PORT}"

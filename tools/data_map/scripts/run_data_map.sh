#!/usr/bin/env bash
set -euo pipefail

DATA_MAP_HOST="${DATA_MAP_HOST:-0.0.0.0}"
DATA_MAP_PORT="${DATA_MAP_PORT:-8000}"

pip install --no-cache-dir fastapi uvicorn
python scripts/generate_snapshot.py
uvicorn app:app --host "${DATA_MAP_HOST}" --port "${DATA_MAP_PORT}"

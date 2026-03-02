#!/usr/bin/env bash
set -euo pipefail

: "${PREFECT_SERVER_HOST:?PREFECT_SERVER_HOST is required}"
: "${PREFECT_SERVER_PORT:?PREFECT_SERVER_PORT is required}"

PREFECT_BOOTSTRAP_PACKAGES="${PREFECT_BOOTSTRAP_PACKAGES:-attrs cachetools lazy-object-proxy packaging pluggy pyrsistent typing-extensions}"

pip install --no-cache-dir "${PREFECT_BOOTSTRAP_PACKAGES}"
prefect server start --host "${PREFECT_SERVER_HOST}" --port "${PREFECT_SERVER_PORT}"

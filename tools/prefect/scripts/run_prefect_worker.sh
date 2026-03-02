#!/usr/bin/env bash
set -euo pipefail

PREFECT_WORKER_DELAY="${PREFECT_WORKER_DELAY:-10}"
PREFECT_WORK_POOL_NAME="${PREFECT_WORK_POOL_NAME:-default}"
PREFECT_BOOTSTRAP_PACKAGES="${PREFECT_BOOTSTRAP_PACKAGES:-attrs cachetools lazy-object-proxy packaging pluggy pyrsistent typing-extensions}"

sleep "${PREFECT_WORKER_DELAY}"
pip install --no-cache-dir "${PREFECT_BOOTSTRAP_PACKAGES}"
prefect work-pool create --type process "${PREFECT_WORK_POOL_NAME}" || true
prefect worker start -p "${PREFECT_WORK_POOL_NAME}"

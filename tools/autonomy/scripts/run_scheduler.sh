#!/usr/bin/env bash
set -euo pipefail

PROFILE="${AUTONOMY_PROFILE:-daily}"
CYCLE_PHASE="${AUTONOMY_CYCLE_PHASE:-full}"
VERIFY_MODE="${AUTONOMY_VERIFY_MODE:-fast}"
INTERVAL_MINUTES="${AUTONOMY_INTERVAL_MINUTES:-30}"
HEARTBEAT_SECONDS="${AUTONOMY_HEARTBEAT_SECONDS:-45}"
DIRTY_POLL_MINUTES="${AUTONOMY_DIRTY_POLL_MINUTES:-10}"
LEARNING_MINUTES="${AUTONOMY_LEARNING_MINUTES:-180}"

exec python -m scripts.maintenance.run_local_scheduler \
  --profile "${PROFILE}" \
  --cycle-phase "${CYCLE_PHASE}" \
  --verify-mode "${VERIFY_MODE}" \
  --interval-minutes "${INTERVAL_MINUTES}" \
  --heartbeat-seconds "${HEARTBEAT_SECONDS}" \
  --dirty-poll-minutes "${DIRTY_POLL_MINUTES}" \
  --learning-minutes "${LEARNING_MINUTES}"

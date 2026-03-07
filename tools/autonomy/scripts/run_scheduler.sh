#!/usr/bin/env bash
set -euo pipefail

PROFILE="${AUTONOMY_PROFILE:-daily}"
CYCLE_PHASE="${AUTONOMY_CYCLE_PHASE:-full}"
VERIFY_MODE="${AUTONOMY_VERIFY_MODE:-fast}"
INTERVAL_MINUTES="${AUTONOMY_INTERVAL_MINUTES:-30}"
HEARTBEAT_SECONDS="${AUTONOMY_HEARTBEAT_SECONDS:-45}"
DIRTY_POLL_MINUTES="${AUTONOMY_DIRTY_POLL_MINUTES:-10}"
LEARNING_MINUTES="${AUTONOMY_LEARNING_MINUTES:-180}"
TEMPORAL_ENABLED="${AUTONOMY_TEMPORAL_ENABLED:-true}"
TEMPORAL_JOBS="${AUTONOMY_TEMPORAL_JOBS:-single_agent_cycle,single_agent_cycle_once,dirty_poll,learning_tune,learning_ingest,learning_memory_maintenance}"
TEMPORAL_ADDRESS="${AUTONOMY_TEMPORAL_ADDRESS:-host.docker.internal:7233}"
TEMPORAL_NAMESPACE="${AUTONOMY_TEMPORAL_NAMESPACE:-default}"
TEMPORAL_TASK_QUEUE="${AUTONOMY_TEMPORAL_TASK_QUEUE:-di-effect-command}"
TEMPORAL_EXECUTION_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS:-1800}"
TEMPORAL_START_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS:-10}"

TEMPORAL_FLAG="--no-temporal-enabled"
case "$(printf '%s' "${TEMPORAL_ENABLED}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on)
    TEMPORAL_FLAG="--temporal-enabled"
    ;;
esac

if [ "${TEMPORAL_FLAG}" = "--temporal-enabled" ]; then
  python -c "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('temporalio') else 1)" \
    || pip install --user "temporalio>=1.8,<2"
fi

exec python -m scripts.maintenance.run_local_scheduler \
  --profile "${PROFILE}" \
  --cycle-phase "${CYCLE_PHASE}" \
  --verify-mode "${VERIFY_MODE}" \
  --interval-minutes "${INTERVAL_MINUTES}" \
  --heartbeat-seconds "${HEARTBEAT_SECONDS}" \
  --dirty-poll-minutes "${DIRTY_POLL_MINUTES}" \
  --learning-minutes "${LEARNING_MINUTES}" \
  "${TEMPORAL_FLAG}" \
  --temporal-jobs "${TEMPORAL_JOBS}" \
  --temporal-address "${TEMPORAL_ADDRESS}" \
  --temporal-namespace "${TEMPORAL_NAMESPACE}" \
  --temporal-task-queue "${TEMPORAL_TASK_QUEUE}" \
  --temporal-execution-timeout-seconds "${TEMPORAL_EXECUTION_TIMEOUT_SECONDS}" \
  --temporal-start-timeout-seconds "${TEMPORAL_START_TIMEOUT_SECONDS}"

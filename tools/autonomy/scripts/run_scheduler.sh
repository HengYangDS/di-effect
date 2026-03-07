#!/usr/bin/env bash
set -euo pipefail

PROFILE="${AUTONOMY_PROFILE:-daily}"
CYCLE_PHASE="${AUTONOMY_CYCLE_PHASE:-full}"
VERIFY_MODE="${AUTONOMY_VERIFY_MODE:-fast}"
INTERVAL_MINUTES="${AUTONOMY_INTERVAL_MINUTES:-30}"
DIRTY_POLL_MINUTES="${AUTONOMY_DIRTY_POLL_MINUTES:-10}"
LEARNING_MINUTES="${AUTONOMY_LEARNING_MINUTES:-180}"
DIRTY_POLL_ENABLED="${AUTONOMY_ENABLE_DIRTY_POLL:-true}"
LEARNING_ENABLED="${AUTONOMY_ENABLE_LEARNING:-true}"
TEMPORAL_ENABLED="${AUTONOMY_TEMPORAL_ENABLED:-true}"
TEMPORAL_JOBS="${AUTONOMY_TEMPORAL_JOBS:-single_agent_cycle,dirty_poll,learning_tune,learning_ingest,learning_memory_maintenance}"
TEMPORAL_ADDRESS="${AUTONOMY_TEMPORAL_ADDRESS:-host.docker.internal:7233}"
TEMPORAL_NAMESPACE="${AUTONOMY_TEMPORAL_NAMESPACE:-default}"
TEMPORAL_TASK_QUEUE="${AUTONOMY_TEMPORAL_TASK_QUEUE:-di-effect-command}"
TEMPORAL_WORKFLOW_NAME="${AUTONOMY_TEMPORAL_WORKFLOW_NAME:-di-effect.command}"
TEMPORAL_EXECUTION_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS:-1800}"
TEMPORAL_START_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS:-10}"
RECONCILE_SECONDS="${AUTONOMY_SCHEDULE_RECONCILE_SECONDS:-300}"

case "$(printf '%s' "${TEMPORAL_ENABLED}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on) ;;
  *)
    echo "AUTONOMY_TEMPORAL_ENABLED must remain enabled under Temporal-only policy." >&2
    exit 2
    ;;
esac

python -c "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('temporalio') else 1)" \
  || pip install --user "temporalio>=1.8,<2"

while true; do
  DIRTY_POLL_FLAG="--enable-dirty-poll"
  case "$(printf '%s' "${DIRTY_POLL_ENABLED}" | tr '[:upper:]' '[:lower:]')" in
    0|false|no|off) DIRTY_POLL_FLAG="--disable-dirty-poll" ;;
  esac
  LEARNING_FLAG="--enable-learning"
  case "$(printf '%s' "${LEARNING_ENABLED}" | tr '[:upper:]' '[:lower:]')" in
    0|false|no|off) LEARNING_FLAG="--disable-learning" ;;
  esac

  python -m scripts.maintenance.manage_temporal_schedules apply \
    --address "${TEMPORAL_ADDRESS}" \
    --namespace "${TEMPORAL_NAMESPACE}" \
    --task-queue "${TEMPORAL_TASK_QUEUE}" \
    --workflow-name "${TEMPORAL_WORKFLOW_NAME}" \
    --temporal-jobs "${TEMPORAL_JOBS}" \
    --profile "${PROFILE}" \
    --cycle-phase "${CYCLE_PHASE}" \
    --verify-mode "${VERIFY_MODE}" \
    --interval-minutes "${INTERVAL_MINUTES}" \
    "${DIRTY_POLL_FLAG}" \
    --dirty-poll-minutes "${DIRTY_POLL_MINUTES}" \
    "${LEARNING_FLAG}" \
    --learning-minutes "${LEARNING_MINUTES}" \
    --execution-timeout-seconds "${TEMPORAL_EXECUTION_TIMEOUT_SECONDS}" \
    --start-timeout-seconds "${TEMPORAL_START_TIMEOUT_SECONDS}"
  sleep "${RECONCILE_SECONDS}"
done

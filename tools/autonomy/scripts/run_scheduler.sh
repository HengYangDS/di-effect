#!/usr/bin/env bash
set -euo pipefail

PROFILE="${AUTONOMY_PROFILE:-daily}"
CYCLE_STAGE="${AUTONOMY_CYCLE_STAGE:-full}"
VERIFY_MODE="${AUTONOMY_VERIFY_MODE:-fast}"
CYCLE_EXECUTOR_MODE="${AUTONOMY_CYCLE_EXECUTOR_MODE:-scheduled}"
INTERVAL_MINUTES="${AUTONOMY_INTERVAL_MINUTES:-30}"
DISCOVERY_MINUTES="${AUTONOMY_DISCOVERY_MINUTES:-180}"
LEARNING_MINUTES="${AUTONOMY_LEARNING_MINUTES:-180}"
LEARNING_ENABLED="${AUTONOMY_ENABLE_LEARNING:-true}"
TEMPORAL_ENABLED="${AUTONOMY_TEMPORAL_ENABLED:-true}"
TEMPORAL_JOBS="${AUTONOMY_TEMPORAL_JOBS:-single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance}"
TEMPORAL_ADDRESS="${AUTONOMY_TEMPORAL_ADDRESS:-host.docker.internal:7233}"
TEMPORAL_NAMESPACE="${AUTONOMY_TEMPORAL_NAMESPACE:-default}"
TEMPORAL_TASK_QUEUE="${AUTONOMY_TEMPORAL_TASK_QUEUE:-di-effect-command}"
TEMPORAL_WORKFLOW_NAME="${AUTONOMY_TEMPORAL_WORKFLOW_NAME:-di-effect.command}"
TEMPORAL_EXECUTION_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS:-3600}"
TEMPORAL_START_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS:-10}"
TEMPORAL_OVERLAP_POLICY="${AUTONOMY_TEMPORAL_OVERLAP_POLICY:-skip}"
TEMPORAL_CATCHUP_WINDOW_SECONDS="${AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS:-0}"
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
    --cycle-stage "${CYCLE_STAGE}" \
    --verify-mode "${VERIFY_MODE}" \
    --cycle-executor-mode "${CYCLE_EXECUTOR_MODE}" \
    --interval-minutes "${INTERVAL_MINUTES}" \
    --discovery-minutes "${DISCOVERY_MINUTES}" \
    "${LEARNING_FLAG}" \
    --learning-minutes "${LEARNING_MINUTES}" \
    --execution-timeout-seconds "${TEMPORAL_EXECUTION_TIMEOUT_SECONDS}" \
    --start-timeout-seconds "${TEMPORAL_START_TIMEOUT_SECONDS}" \
    --overlap-policy "${TEMPORAL_OVERLAP_POLICY}" \
    --catchup-window-seconds "${TEMPORAL_CATCHUP_WINDOW_SECONDS}"
  sleep "${RECONCILE_SECONDS}"
done

#!/usr/bin/env bash
set -euo pipefail

PROFILE="${AUTONOMY_PROFILE:-daily}"
CYCLE_PHASE="${AUTONOMY_CYCLE_PHASE:-full}"
VERIFY_MODE="${AUTONOMY_VERIFY_MODE:-fast}"
INTERVAL_MINUTES="${AUTONOMY_INTERVAL_MINUTES:-30}"
HEARTBEAT_SECONDS="${AUTONOMY_HEARTBEAT_SECONDS:-45}"
DIRTY_POLL_MINUTES="${AUTONOMY_DIRTY_POLL_MINUTES:-10}"
LEARNING_MINUTES="${AUTONOMY_LEARNING_MINUTES:-180}"
TEMPORAL_SHADOW_ENABLED="${AUTONOMY_TEMPORAL_SHADOW_ENABLED:-true}"
TEMPORAL_SHADOW_JOBS="${AUTONOMY_TEMPORAL_SHADOW_JOBS:-dirty_poll,learning_tune}"
TEMPORAL_PRIMARY_ENABLED="${AUTONOMY_TEMPORAL_PRIMARY_ENABLED:-true}"
TEMPORAL_PRIMARY_JOBS="${AUTONOMY_TEMPORAL_PRIMARY_JOBS:-single_agent_cycle,single_agent_cycle_once,dirty_poll,learning_tune,learning_ingest,learning_memory_maintenance}"
TEMPORAL_SHADOW_READ_ONLY="${AUTONOMY_TEMPORAL_SHADOW_READ_ONLY:-true}"
TEMPORAL_SHADOW_ADDRESS="${AUTONOMY_TEMPORAL_SHADOW_ADDRESS:-host.docker.internal:7233}"
TEMPORAL_SHADOW_NAMESPACE="${AUTONOMY_TEMPORAL_SHADOW_NAMESPACE:-default}"
TEMPORAL_SHADOW_TASK_QUEUE="${AUTONOMY_TEMPORAL_SHADOW_TASK_QUEUE:-di-effect-shadow}"
TEMPORAL_SHADOW_EXECUTION_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_SHADOW_EXECUTION_TIMEOUT_SECONDS:-1800}"
TEMPORAL_SHADOW_START_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_SHADOW_START_TIMEOUT_SECONDS:-10}"

TEMPORAL_SHADOW_FLAG="--no-temporal-shadow-enabled"
case "$(printf '%s' "${TEMPORAL_SHADOW_ENABLED}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on)
    TEMPORAL_SHADOW_FLAG="--temporal-shadow-enabled"
    ;;
esac

TEMPORAL_SHADOW_READ_ONLY_FLAG="--temporal-shadow-read-only"
case "$(printf '%s' "${TEMPORAL_SHADOW_READ_ONLY}" | tr '[:upper:]' '[:lower:]')" in
  0|false|no|off)
    TEMPORAL_SHADOW_READ_ONLY_FLAG="--no-temporal-shadow-read-only"
    ;;
esac

TEMPORAL_PRIMARY_FLAG="--no-temporal-primary-enabled"
case "$(printf '%s' "${TEMPORAL_PRIMARY_ENABLED}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on)
    TEMPORAL_PRIMARY_FLAG="--temporal-primary-enabled"
    ;;
esac

if [ "${TEMPORAL_SHADOW_FLAG}" = "--temporal-shadow-enabled" ] || [ "${TEMPORAL_PRIMARY_FLAG}" = "--temporal-primary-enabled" ]; then
  python -c "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('temporalio') else 1)" \
    || pip install --user "temporalio>=1.8,<2"
fi

if [ "${TEMPORAL_PRIMARY_FLAG}" = "--temporal-primary-enabled" ]; then
  python -m scripts.maintenance.manage_temporal_shadow start
  python -m scripts.maintenance.manage_temporal_shadow doctor --require-running --require-healthy --probe-workflow-status --max-dispatch-rows 20
fi

exec python -m scripts.maintenance.run_local_scheduler \
  --profile "${PROFILE}" \
  --cycle-phase "${CYCLE_PHASE}" \
  --verify-mode "${VERIFY_MODE}" \
  --interval-minutes "${INTERVAL_MINUTES}" \
  --heartbeat-seconds "${HEARTBEAT_SECONDS}" \
  --dirty-poll-minutes "${DIRTY_POLL_MINUTES}" \
  --learning-minutes "${LEARNING_MINUTES}" \
  "${TEMPORAL_SHADOW_FLAG}" \
  --temporal-shadow-jobs "${TEMPORAL_SHADOW_JOBS}" \
  "${TEMPORAL_PRIMARY_FLAG}" \
  --temporal-primary-jobs "${TEMPORAL_PRIMARY_JOBS}" \
  "${TEMPORAL_SHADOW_READ_ONLY_FLAG}" \
  --temporal-shadow-address "${TEMPORAL_SHADOW_ADDRESS}" \
  --temporal-shadow-namespace "${TEMPORAL_SHADOW_NAMESPACE}" \
  --temporal-shadow-task-queue "${TEMPORAL_SHADOW_TASK_QUEUE}" \
  --temporal-shadow-execution-timeout-seconds "${TEMPORAL_SHADOW_EXECUTION_TIMEOUT_SECONDS}" \
  --temporal-shadow-start-timeout-seconds "${TEMPORAL_SHADOW_START_TIMEOUT_SECONDS}"

#!/usr/bin/env bash
set -euo pipefail

: "${AUTONOMY_PROFILE:?AUTONOMY_PROFILE is required}"
: "${AUTONOMY_CYCLE_STAGE:?AUTONOMY_CYCLE_STAGE is required}"
: "${AUTONOMY_VERIFY_MODE:?AUTONOMY_VERIFY_MODE is required}"
: "${AUTONOMY_CYCLE_EXECUTOR_MODE:?AUTONOMY_CYCLE_EXECUTOR_MODE is required}"
: "${AUTONOMY_INTERVAL_MINUTES:?AUTONOMY_INTERVAL_MINUTES is required}"
: "${AUTONOMY_DISCOVERY_MINUTES:?AUTONOMY_DISCOVERY_MINUTES is required}"
: "${AUTONOMY_LEARNING_MINUTES:?AUTONOMY_LEARNING_MINUTES is required}"
: "${AUTONOMY_ENABLE_LEARNING:?AUTONOMY_ENABLE_LEARNING is required}"
: "${AUTONOMY_TEMPORAL_ENABLED:?AUTONOMY_TEMPORAL_ENABLED is required}"
: "${AUTONOMY_TEMPORAL_JOBS:?AUTONOMY_TEMPORAL_JOBS is required}"
: "${AUTONOMY_TEMPORAL_ADDRESS:?AUTONOMY_TEMPORAL_ADDRESS is required}"
: "${AUTONOMY_TEMPORAL_NAMESPACE:?AUTONOMY_TEMPORAL_NAMESPACE is required}"
: "${AUTONOMY_TEMPORAL_TASK_QUEUE:?AUTONOMY_TEMPORAL_TASK_QUEUE is required}"
: "${AUTONOMY_TEMPORAL_WORKFLOW_NAME:?AUTONOMY_TEMPORAL_WORKFLOW_NAME is required}"
: "${AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS:?AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS is required}"
: "${AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS:?AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS is required}"
: "${AUTONOMY_TEMPORAL_OVERLAP_POLICY:?AUTONOMY_TEMPORAL_OVERLAP_POLICY is required}"
: "${AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS:?AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS is required}"
: "${AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_PATH:?AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_PATH is required}"
: "${AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS:?AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS is required}"
: "${AUTONOMY_REMOVE_SCHEDULES_WHEN_WORKER_STALE:?AUTONOMY_REMOVE_SCHEDULES_WHEN_WORKER_STALE is required}"
: "${AUTONOMY_SCHEDULE_RECONCILE_SECONDS:?AUTONOMY_SCHEDULE_RECONCILE_SECONDS is required}"

PROFILE="${AUTONOMY_PROFILE}"
CYCLE_STAGE="${AUTONOMY_CYCLE_STAGE}"
VERIFY_MODE="${AUTONOMY_VERIFY_MODE}"
CYCLE_EXECUTOR_MODE="${AUTONOMY_CYCLE_EXECUTOR_MODE}"
INTERVAL_MINUTES="${AUTONOMY_INTERVAL_MINUTES}"
DISCOVERY_MINUTES="${AUTONOMY_DISCOVERY_MINUTES}"
LEARNING_MINUTES="${AUTONOMY_LEARNING_MINUTES}"
LEARNING_ENABLED="${AUTONOMY_ENABLE_LEARNING}"
TEMPORAL_ENABLED="${AUTONOMY_TEMPORAL_ENABLED}"
TEMPORAL_JOBS="${AUTONOMY_TEMPORAL_JOBS}"
TEMPORAL_ADDRESS="${AUTONOMY_TEMPORAL_ADDRESS}"
TEMPORAL_NAMESPACE="${AUTONOMY_TEMPORAL_NAMESPACE}"
TEMPORAL_TASK_QUEUE="${AUTONOMY_TEMPORAL_TASK_QUEUE}"
TEMPORAL_WORKFLOW_NAME="${AUTONOMY_TEMPORAL_WORKFLOW_NAME}"
TEMPORAL_EXECUTION_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS}"
TEMPORAL_START_TIMEOUT_SECONDS="${AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS}"
TEMPORAL_OVERLAP_POLICY="${AUTONOMY_TEMPORAL_OVERLAP_POLICY}"
TEMPORAL_CATCHUP_WINDOW_SECONDS="${AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS}"
TEMPORAL_WORKER_HEARTBEAT_PATH="${AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_PATH}"
TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS="${AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS}"
REMOVE_SCHEDULES_WHEN_WORKER_STALE="${AUTONOMY_REMOVE_SCHEDULES_WHEN_WORKER_STALE}"
RECONCILE_SECONDS="${AUTONOMY_SCHEDULE_RECONCILE_SECONDS}"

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

  if ! python - <<PY
import json
import time
from pathlib import Path

raw_path = """${TEMPORAL_WORKER_HEARTBEAT_PATH}""".strip()
max_age_seconds = int("""${TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS}""" or "180")
candidate = Path(raw_path or 'var/artifacts/autonomy/temporal_worker_heartbeat.json')
if not candidate.is_absolute():
    candidate = Path.cwd() / candidate
if not candidate.exists():
    raise SystemExit(1)
try:
    payload = json.loads(candidate.read_text(encoding='utf-8'))
except Exception:
    payload = {}
state = str(payload.get('state') or '').strip().lower()
if state not in {'running', 'starting'}:
    raise SystemExit(1)
raw_ts = str(payload.get('generated_at') or '').strip()
if raw_ts.endswith('Z'):
    raw_ts = raw_ts[:-1] + '+00:00'
if raw_ts:
    try:
        timestamp = float(__import__('datetime').datetime.fromisoformat(raw_ts).timestamp())
    except Exception:
        timestamp = candidate.stat().st_mtime
else:
    timestamp = candidate.stat().st_mtime
age = time.time() - float(timestamp)
raise SystemExit(0 if age <= max(10, max_age_seconds) else 1)
PY
  then
    echo "Temporal worker heartbeat stale; skip apply in this cycle." >&2
    case "$(printf '%s' "${REMOVE_SCHEDULES_WHEN_WORKER_STALE}" | tr '[:upper:]' '[:lower:]')" in
      1|true|yes|on)
        python -m scripts.maintenance.manage_temporal_schedules remove \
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
          --catchup-window-seconds "${TEMPORAL_CATCHUP_WINDOW_SECONDS}" || true
        ;;
    esac
    sleep "${RECONCILE_SECONDS}"
    continue
  fi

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

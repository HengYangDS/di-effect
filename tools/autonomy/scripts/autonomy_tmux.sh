#!/usr/bin/env bash
set -euo pipefail

: "${AUTONOMY_REPO_ROOT:?AUTONOMY_REPO_ROOT is required}"
: "${AUTONOMY_TMUX_SESSION:?AUTONOMY_TMUX_SESSION is required}"

ROOT="${AUTONOMY_REPO_ROOT}"
cd "${ROOT}"

SESSION="${AUTONOMY_TMUX_SESSION}"
LOG_FILE="${ROOT}/var/tools/autonomy/logs/local_scheduler.stdout.log"

if ! tmux has-session -t "${SESSION}" 2>/dev/null; then
  tmux new-session -d -s "${SESSION}" -n "scheduler" "tail -n 200 -F '${LOG_FILE}'"
  tmux split-window -v -t "${SESSION}:scheduler" "bash -lc 'while true; do date -u +%FT%TZ; python -m scripts.maintenance.manage_autonomy_runtime status --runtime auto --require-running --require-healthy; sleep 15; done'"
  tmux new-window -t "${SESSION}" -n "shell" "bash"
fi

exec tmux attach -t "${SESSION}"

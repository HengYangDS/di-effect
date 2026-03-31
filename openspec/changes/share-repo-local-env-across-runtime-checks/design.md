# Design: Share Repo-Local Env Across Runtime Checks

## Context

The repo already keeps tracked tool env state under `.config/env/tools/`, but linked task
worktrees share runtime state with the primary checkout and do not always duplicate the local env
overlay.

Three runtime surfaces had drifted:

1. MCP template variable rendering
1. `agents status` execution-mode reporting
1. `run_work_tracking_provider` readiness and probe execution

That drift made local readiness depend on whichever process env happened to be exported and caused
false negatives when the tracked primary-worktree overlay was the real source of truth.

---

## Decisions

1. Reuse the repo-owned tools env resolver everywhere.
   Task worktrees first resolve their own tracked overlay, then fall back to the primary
   checkout's local tools env file, and only then rely on example defaults or process env.
1. Treat tracked repo env as authoritative for template vars.
   MCP template rendering consumes repo-loaded values first and uses process env only for keys that
   the tracked overlay does not define.
1. Share one provider env overlay across runtime status surfaces.
   `agents status` and `run_work_tracking_provider` both load the same work-tracking env overlay so
   control-plane status, provider summaries, and runtime probes evaluate the same effective config.
1. Keep the auth probe informative but not fatal when direct bearer auth already exists.
   If the local MCP endpoint is reachable and a direct bearer header is configured, auth-endpoint
   reachability remains useful diagnostic detail but no longer blocks runtime readiness.

---

## Consequences

- Task-worktree smokes stop requiring duplicated `.env.tools.local` files or equivalent shell
  exports.
- Structured JSON payloads now carry enough env-overlay detail to explain why readiness passed or
  failed.
- Local YouTrack readiness still fails closed when the MCP endpoint is down or when no direct auth
  path exists.

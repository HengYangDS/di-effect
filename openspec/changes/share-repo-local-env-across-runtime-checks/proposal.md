# Proposal: Share Repo-Local Env Across Runtime Checks

---

## Why

Linked `task/*` worktrees run local status, MCP projection, and work-tracking runtime probes from
checkouts that may not carry their own `.config/env/tools/.env.tools.local`.

Before this change, those surfaces could disagree about provider readiness. MCP template rendering
could prefer process env values over tracked repo-local values, and task-worktree runtime checks
could miss the primary checkout's local tools env overlay entirely. That made readiness depend on
shell exports instead of tracked repo state and produced misleading missing-env failures.

---

## What Changes

In scope:

- Route MCP template env rendering through the repo-owned tools env loader and prefer tracked
  repo-local values before falling back to process env.
- Let linked task worktrees reuse the primary checkout's `.config/env/tools/.env.tools.local` when
  the task worktree does not have its own local overlay.
- Make `agents status` and `run_work_tracking_provider` share one work-tracking env overlay and
  expose it in structured output.
- Treat local YouTrack auth-endpoint failures as advisory when direct bearer auth is already
  configured and the MCP endpoint itself is reachable.

Out of scope:

- Changing the single-master work-tracking provider policy.
- Adding hidden provider mutations to local `agents` commands.
- Disabling local YouTrack auth probing when no direct bearer auth path exists.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=task-worktree runtime checks and MCP projections must resolve one
  tracked repo-local env overlay and keep direct-bearer auth probe failures advisory when the MCP
  endpoint is already reachable; facet:surface=agents-cli,mcp,work-tracking; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `packages/di-effect-cli/src/di_effect_cli/agents/state/execution_mode.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/_config_template_env.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/env.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py`
  - `scripts/run/run_work_tracking_provider.py`
  - `tests/unit/di_effect_cli/test_agents_core.py`
  - `tests/unit/di_effect_tooling/test_mcp_config.py`
  - `tests/unit/di_effect_tooling/test_repo_env.py`
  - `tests/unit/di_effect_tooling/test_work_tracking_runtime_probe.py`
  - `tests/unit/scripts/test_run_work_tracking_provider.py`

- Interfaces, migrations, or operational risks:

  - Structured runtime status surfaces now include the resolved repo-local env overlay.
  - Task-worktree readiness now depends on tracked repo env resolution instead of ad hoc shell
    exports.
  - Local YouTrack MCP endpoint reachability remains authoritative; auth-endpoint failures become
    advisory only when direct bearer auth is already configured.

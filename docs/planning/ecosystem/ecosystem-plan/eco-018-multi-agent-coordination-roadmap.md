---
Status: stable
Date: 2026-04-14
---

# Multi-Agent Coordination Roadmap

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

> **Section Goal**: Define the staged rollout for cross-provider, unattended agent coordination.

Phase 1 (Shared State + Identity):

- Enforce unique `AGENT_ID` per agent (`<provider>-<session>`).
- Require `CONTROL_PLANE_RUNTIME_DIR` for shared storage and consistent locks.
- Standardize heartbeats with provider/model/capabilities metadata.

Phase 2 (Task Intake + Scoring):

- Route work through control-plane tasks with explicit scope/priority/files.
- Enforce scoring via [`.config/tooling/control_plane/score.toml`][ref-1].
- Capture file overlap via `--files-from-git` by default.

Phase 3 (Autopilot + Watch):

- Deploy `watch --daemon` per agent for heartbeat + board refresh.
- Use `autopilot --max-cycles 1 --max-leases 1 --json-lines` for bounded, machine-readable telemetry
  unless a persistent loop is explicitly authorized.
- Auto-release idle leases with policy-configured thresholds.

Phase 4 (Git Automation + Safety):

- Default `branch_strategy=task` with `git.lock` serialization and
  `protect_shared_worktree_branch_switch`.
- Enable unattended inclusion via `auto_include_unrelated` and `auto_include_untracked` (or
  `allow_untracked`).
- Enforce `max_files`/`max_lines` to keep commits bounded.

Phase 5 (Cross-Provider Compatibility):

- Normalize file paths to forward slashes in task metadata.
- Standardize JSONL output for automation integrations.
- Keep Chronicle as the cross-provider fact stream.

Phase 6 (Testing + Hardening):

- Add integration tests for lease overlap, stale takeover, and git guardrails.
- Add smoke tests for `autopilot` and `commit --plan --json`.

[ref-1]: ../../../../.config/tooling/control_plane/score.toml

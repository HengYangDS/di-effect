# Multi-Agent Coordination Roadmap

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

> **Section Goal**: Define the staged rollout for cross-provider, unattended agent coordination.

Phase 1 (Shared State + Identity):

- Enforce unique `AGENT_ID` per agent (`<provider>-<session>`).
- Require `AGENTS_DIR` for shared storage and consistent locks.
- Standardize heartbeats with provider/model/capabilities metadata.

Phase 2 (Task Intake + Scoring):

- Route work through control-plane tasks with explicit scope/priority/files.
- Enforce scoring via [`.config/tooling/agents/score.toml`](../../../../.config/tooling/agents/score.toml).
- Capture file overlap via `--files-from-git` by default.

Phase 3 (Autopilot + Watch):

- Deploy `watch --daemon` per agent for heartbeat + board refresh.
- Use `autopilot --json-lines` for machine-readable telemetry.
- Auto-release idle claims with policy-configured thresholds.

Phase 4 (Git Automation + Safety):

- Default `branch_strategy=agent` with `git.lock` serialization.
- Enable unattended inclusion via `auto_include_unrelated` and `auto_include_untracked` (or
  `allow_untracked`).

- Enforce `max_files`/`max_lines` to keep commits bounded.

Phase 5 (Cross-Provider Compatibility):

- Normalize file paths to forward slashes in task metadata.
- Standardize JSONL output for automation integrations.
- Keep `events.log` as SSOT across providers (Codex/Claude/etc.).

Phase 6 (Testing + Hardening):

- Add integration tests for claim overlap, stale takeover, and git guardrails.
- Add smoke tests for `autopilot` and `commit --plan --json`.

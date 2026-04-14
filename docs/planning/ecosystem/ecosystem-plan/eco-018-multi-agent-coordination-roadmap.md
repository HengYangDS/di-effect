---
Status: stable
Date: 2026-04-14
---

# Multi-Agent Coordination Roadmap

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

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
- Keep Chronicle as the cross-provider fact stream.

Phase 6 (Testing + Hardening):

- Add integration tests for claim overlap, stale takeover, and git guardrails.
- Add smoke tests for `autopilot` and `commit --plan --json`.

Phase 7 (Semantic Routing + Conflict Resolution):

- Implement semantic task routing based on capability match and file overlap density.
- Automatic conflict detection for multi-agent concurrent writes to the same subject.
- Governance-led resolution: lock-and-wait vs. branch-and-merge strategies.

Phase 8 (Autonomous Self-Repair + Meta-Thinking):

- Integrate Meta-Thinking signals (compaction required, violations) into agent intake.
- Auto-generate repair tasks for architectural drift or quality debt.
- Enable unattended "hygiene waves" driven by autopilot fleets.

Phase 9 (Cross-Worktree Integration + Full Autopilot):

- Fully unattended worktree lifecycle: create -> implement -> prove -> archive.
- Orchestrate cross-worktree dependencies without human checkpointing.
- Self-hosting coordination: agents monitoring and scaling the coordination plane.

# Archive: Control-Plane Unified Operating Baseline

- **Doc ID**: DOC-GUIDE-170
- **Status**: Superseded (Historical Baseline)
- **Last Updated**: 2026-03-28
- **Owner**: Architecture Committee
- **Reference map**: [Guides - Reference](../README.md)
- **Back**: [Guides - Reference](../README.md)

## Deprecation Notice (2026-03-17)

This document is retained as a historical control-plane operating baseline. It is no longer the
authoritative target-state design.

Authoritative replacement set:

1. [Blueprint README](../../../operations/blueprint/README.md)
1. [Local-First Pluggable Architecture](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
1. [Kernel Convergence and Residue Erasure](../../../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md)
1. [Tool Capability Contract](../../../operations/blueprint/bp-006-tool-capability-contract-openspec.md)

Interpretation rule:

1. Keep this document for migration traceability only.
1. When conflicts exist, follow the replacement set above.

______________________________________________________________________

## Purpose

This document records the previous normative operating model for human + agents execution in this
repo.

- Legacy control-plane baseline semantics define governance, contracts, gates, and learning loops.
- `control-plane` was used as runtime coordination kernel and automation execution path.
- [MCP](../../../../tools/mcp/README.md) provides cross-agent and cross-IDE interoperability.
- [SKILLS](../../../../skills/README.md) provide reusable, tested operational knowledge.

The design goal is autonomous-by-default execution with bounded risk and full traceability.

______________________________________________________________________

## Layered Architecture

1. Governance Plane (`legacy control-plane baseline`): policy profiles, SSOT/ADR rules, approval gates.
1. Contract Plane (`legacy control-plane baseline`): task/change/evidence contracts and required fields.
1. Runtime Plane (`control-plane`): events, claims, locks, doctor/focus/watch/autopilot/commit.
1. Validation Plane (`legacy baseline` + `control-plane`): policy/test/doc gates and commit plan policy.
1. Memory Plane (`MCP` + `SKILLS`): cross-session recall and knowledge promotion.
1. Learning Plane (`legacy control-plane baseline`): metrics, failure taxonomy, and threshold tuning.

______________________________________________________________________

## Policy Profiles

Canonical profiles are stored in:

- [`.config/tooling/agents/profiles/interactive.toml`](../../../../.config/tooling/agents/profiles/interactive.toml)
- [`.config/tooling/agents/profiles/supervised.toml`](../../../../.config/tooling/agents/profiles/supervised.toml)
- [`.config/tooling/agents/profiles/unattended.toml`](../../../../.config/tooling/agents/profiles/unattended.toml)

Usage examples:

```bash
python -m scripts.run.run_agentic_workflow --profile quick --git-config .config/tooling/agents/profiles/interactive.toml
python -m scripts.run.run_agentic_workflow --profile standard --git-config .config/tooling/agents/profiles/supervised.toml
python -m di_effect_cli.agents.cli autopilot --json-lines --git-config .config/tooling/agents/profiles/unattended.toml
```

Default mapping:

1. `interactive`: local coding with strict boundaries and no auto-include.
1. `supervised`: agent executes, human approves release, commit planning is default.
1. `unattended`: scheduled maintenance lanes with bounded auto-include and revisit enforcement.

______________________________________________________________________

## Canonical Contracts

### TaskContract

Required now:

- `task_id`, `title`, `scope`, `priority`, `files`, `status`

Required by v1 enforcement:

- `goal`, `acceptance`, `risk_budget`, `owner`

Historical mapping:

- Legacy `owner` is the old task-accountability field.
- The current live control-plane contract uses `responsible_agent_id`.
- Do not introduce new live control-plane payloads or docs with the bare task-contract key `owner`.

### ChangeContract

- `diff_budget`: max files and lines per commit batch.
- `test_budget`: fast/full mode and required result.
- `doc_budget`: SSOT impact and documentation requirements.
- `rollback_plan`: explicit revert/recovery path.

### EvidenceContract

- `evidence_tag`
- `assumptions_path`
- `logs` and key artifacts
- `revisit` status

All autonomous runs must carry an evidence tag and assumption log path.

______________________________________________________________________

## Event Envelope Standard

Historical control-plane transition log remained append-only JSONL and runtime SSOT.

Target envelope fields:

- `event_id`
- `ts`
- `trace_id`
- `actor` (`kind`, `id`, optional provider/model)
- `type`
- `task_id`
- `payload`
- `result`
- `policy_profile`

Backward compatibility rule:

- Existing control-plane events are valid.
- New writes are enriched by the runtime writer; legacy lines remain readable and are
  normalized by loaders.

______________________________________________________________________

## Unified State Model

Runtime source statuses remain `now`, `next`, `blocked`, `done`.

Projected task states are derived from runtime events:

1. `intake`
1. `ready`
1. `claimed`
1. `implementing`
1. `validating`
1. `review_required`
1. `committable`
1. `merged`
1. `learned`
1. `blocked`

Projection rule:

- Keep control-plane storage compact.
- Derive projected states from event families and gate outcomes.
- Surface projected state counts in `doctor` summary and board snapshots for operator visibility.

______________________________________________________________________

## Human Gates (Only Three)

1. Scope Gate: required when ownership/scope is ambiguous.
1. Architecture/API Gate: required for public API or ADR-impacting changes.
1. Release Gate: required for protected branch promotion.

All other stages execute autonomously under the selected policy profile.

______________________________________________________________________

## Memory and Knowledge Stack

### L1 Event Memory (default)

- Source: legacy local transition log + `var/evidence/<tag>/`.
- Output: compact memory cards with links to task, commit, evidence.

### L2 MCP Memory (lightweight)

- Add `di-effect-memory` MCP server backed by local SQLite + JSONL.

- Minimum tools:

  - `remember_decision`
  - `remember_failure_pattern`
  - `recall`
  - `compact_memory`
  - `promote_to_skill_candidate`

### L3 Skills Memory

- Promote repeated, high-value memory patterns into [tracked skills](../../../../skills/README.md).
- Each skill must include trigger guidance, deterministic scripts when needed, and contract tests.

Memory entry minimum metadata:

- `source_path`
- `task_id`
- `commit_sha`
- `confidence`
- `ttl_days`

______________________________________________________________________

## Command Policy

1. Prefer `commit --plan` before any commit execution.
1. Use `--json-lines` for machine integrations.
1. Keep `max_claims=1` for unattended multi-agent runs.
1. Require `--evidence-tag` for unattended lanes.
1. Use `--fail-on-revisit` in maintenance automation.

______________________________________________________________________

## Cross-IDE and Portability

The model is IDE-agnostic by design:

- Core control surface:
  [CLI](../../../../packages/di-effect-cli/src/di_effect_cli/agents/cli.py) +
  [MCP](../../../../tools/mcp/README.md) + control-plane state.
- IDE clients are adapters only.
- PyCharm, AI Assistant, Junie, and other MCP-capable clients share the same runtime semantics.

______________________________________________________________________

## Rollout Path

1. Phase 0 (Week 1-2): publish profiles and eliminate rule/config contradictions.
1. Phase 1 (Week 3-4): enforce contract fields and event envelope additions.
1. Phase 2 (Week 5-8): state projection + gate-driven transitions.
1. Phase 3 (Week 9-10): unattended low-risk lanes with memory feedback enabled.
1. Phase 4 (Week 11-12): weekly metrics and threshold tuning loop.

______________________________________________________________________

## Definition of Done

1. All agent runs carry contract metadata, `trace_id`, and `evidence_tag`.
1. All commits pass through `commit --plan`.
1. Human approvals occur only at the three defined gates.
1. Weekly metrics are generated from event streams.
1. Memory entries are traceable and can be promoted to skills.

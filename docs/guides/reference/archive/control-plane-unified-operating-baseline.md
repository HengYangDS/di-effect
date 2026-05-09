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
1. [Local-First Pluggable Architecture][ref-1]
1. [Kernel Convergence and Residue Erasure][ref-2]
1. [Tool Capability Contract][ref-3]

Interpretation rule:

1. Keep this document for migration traceability only.
1. When conflicts exist, follow the replacement set above.

---

## Purpose

This document records the previous normative operating model for human + agents execution in this
repo.

- Historical control-plane baseline semantics define governance, contracts, gates, and learning
  loops.
- `control-plane` was used as runtime coordination kernel and automation execution path.
- [MCP](../../../../tools/mcp/README.md) provides cross-agent and cross-IDE interoperability.
- [SKILLS](../../../../skills/README.md) provide reusable, tested operational knowledge.

The design goal is autonomous-by-default execution with bounded risk and full traceability.

---

## Layered Architecture

1. Governance Plane (`historical control-plane baseline`): policy profiles, SSOT/ADR rules, approval
   gates.
1. Contract Plane (`historical control-plane baseline`): task/change/evidence contracts and required
   fields.
1. Runtime Plane (`control-plane`): events, claims, locks, doctor/focus/watch/autopilot/commit.
1. Validation Plane (`historical baseline` + `control-plane`): policy/test/doc gates and commit plan
   policy.
1. Memory Plane (`MCP` + `SKILLS`): cross-session recall and knowledge promotion.
1. Learning Plane (`historical control-plane baseline`): metrics, failure taxonomy, and threshold
   tuning.

---

## Policy Profiles

Canonical profiles are stored in:

- [`.config/tooling/control_plane/profiles/interactive.toml`][ref-4]
- [`.config/tooling/control_plane/profiles/supervised.toml`][ref-5]
- [`.config/tooling/control_plane/profiles/unattended.toml`][ref-6]

Usage examples:

```bash
di-effect repo workflow agentic --profile quick --mcp-profile agentic-memory --work-provider control_plane --git-config .config/tooling/control_plane/profiles/interactive.toml
di-effect repo workflow agentic --profile standard --mcp-profile agentic-memory --work-provider control_plane --git-config .config/tooling/control_plane/profiles/supervised.toml
di-effect control-plane --agent "$AGENT_ID" autopilot --max-cycles 1 --max-leases 1 --json-lines --git-config .config/tooling/control_plane/profiles/unattended.toml
```

Default mapping:

1. `interactive`: local coding with strict boundaries and no auto-include.
1. `supervised`: agent executes, human approves release, commit planning is default.
1. `unattended`: scheduled maintenance lanes with bounded auto-include and revisit enforcement.

---

## Canonical Contracts

### TaskContract

Required now:

- `task_id`, `title`, `scope`, `priority`, `files`, `status`

Required by v1 enforcement:

- `goal`, `acceptance`, `risk_budget`, `owner`

Historical mapping:

- Historical `owner` is the old task-accountability field.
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

---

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
- New writes are enriched by the runtime writer; historical lines remain readable and are normalized
  by loaders.

---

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

---

## Human Gates (Only Three)

1. Scope Gate: required when ownership/scope is ambiguous.
1. Architecture/API Gate: required for public API or ADR-impacting changes.
1. Release Gate: required for protected branch promotion.

All other stages execute autonomously under the selected policy profile.

---

## Memory and Knowledge Stack

### L1 Event Memory (default)

- Source: historical local transition log + `var/evidence/<tag>/`.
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
- Each skill must include trigger guidance, deterministic scripts when the relevant scope requires
  it, and contract tests.

Memory entry minimum metadata:

- `source_path`
- `task_id`
- `commit_sha`
- `confidence`
- `ttl_days`

---

## Command Policy

1. Prefer `commit --plan` before any commit execution.
1. Use `--json-lines` for machine integrations.
1. Keep `max_claims=1` for unattended multi-agent runs.
1. Use command-supported artifact outputs for unattended evidence.
1. Fail maintenance automation when cycle or handoff-recovery artifacts report revisit work.

---

## Cross-IDE and Portability

The model is IDE-agnostic by design:

- Core control surface:
  [CLI](../../../../packages/di-effect-cli/src/di_effect_cli/control_plane/__main__.py) +
  [MCP](../../../../tools/mcp/README.md) + control-plane state.
- IDE clients are adapters only.
- PyCharm, AI Assistant, Junie, and other MCP-capable clients share the same runtime semantics.

---

## Rollout Path

1. Phase 0 (Week 1-2): publish profiles and eliminate rule/config contradictions.
1. Phase 1 (Week 3-4): enforce contract fields and event envelope additions.
1. Phase 2 (Week 5-8): state projection + gate-driven transitions.
1. Phase 3 (Week 9-10): unattended low-risk lanes with memory feedback enabled.
1. Phase 4 (Week 11-12): weekly metrics and threshold tuning loop.

---

## Definition of Done

1. All agent runs carry contract metadata, `trace_id`, and `evidence_tag`.
1. All commits pass through `commit --plan`.
1. Human approvals occur only at the three defined gates.
1. Weekly metrics are generated from event streams.
1. Memory entries are traceable and can be promoted to skills.

[ref-1]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-2]: ../../../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
[ref-3]: ../../../operations/blueprint/bp-006-tool-capability-contract-openspec.md
[ref-4]: ../../../../.config/tooling/control_plane/profiles/interactive.toml
[ref-5]: ../../../../.config/tooling/control_plane/profiles/supervised.toml
[ref-6]: ../../../../.config/tooling/control_plane/profiles/unattended.toml

# Proposal: Control Plane Infra Relation Proof

---

## Why

`di-effect-control-plane-task-coordination` owns task, lease, sync-state, and commit-guardrail
coordination semantics. Some of those flows use tracked `.config/` control-plane configuration or
repo baseline wiring, so the activation contract allows coactivation with
`di-effect-repo-infrastructure-governance`.

That relation is real but was unproved in the retained proof ledger before this change. This change
proves the owner decision for the common case where a control-plane mechanism update touches repo
infrastructure surfaces: control-plane coordination remains primary, and repo infrastructure
governance supplies the baseline/config supporting boundary.

---

## What Changes

In scope:

- Add one control-plane-owned composition proof for control-plane configuration or guardrail work
  that also needs repo baseline governance.
- Add an `agent-surface-contracts` scenario for that relation proof ownership.
- Validate skill proof, skill scan, OpenSpec, docs, and changed-scope policy.

Out of scope:

- No activation contract relation changes.
- No control-plane runtime behavior, task schema, lease semantics, or repo baseline behavior
  changes.
- No new skill, registry, proof ledger, or per-skill eval file.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=control-plane-infra-relation-proof; reuse=extend; change=prove
  repo infrastructure remains supporting when control-plane coordination owns the task-state or
  guardrail mechanism; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - The proof report should cover one additional optional relation without changing activation
    contract ownership.

# Proposal: Workspace Control Plane Relation Proof

---

## Why

Workspace bootstrap already treats role-matrix and MCP output as projections and requires
`control-plane sync-state` before the substrate can be trusted. The activation contract declares
coactivation with `di-effect-control-plane-task-coordination`, but the existing bootstrap
composition proof only names docs, MCP, and repo infrastructure supporting boundaries.

This change extends the existing bootstrap composition proof instead of adding another proof case.
The goal is to prove that control-plane state is a supporting readiness boundary during bootstrap,
not the primary owner of workspace substrate setup.

---

## What Changes

In scope:

- Extend the existing `bootstrap-profile-infra-composition` proof to include control-plane task
  coordination as a supporting boundary.
- Add an `agent-surface-contracts` scenario for the bootstrap-owned relation proof.
- Validate skill proof, skill scan, OpenSpec, docs, and changed-scope policy.

Out of scope:

- No new skill, proof ledger, registry, or per-skill eval file.
- No activation contract relation changes.
- No control-plane runtime, MCP profile, role-matrix, or workspace behavior changes.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=workspace-control-plane-relation-proof; reuse=extend;
  change=prove control-plane readiness remains a supporting boundary for workspace bootstrap;
  facet:surface=skills

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - The proof report should cover one additional optional relation without increasing proof case
    count or changing activation contract ownership.

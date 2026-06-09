# Proposal: dual-rail-next-wave-closure

---

## Why

The current dev line has landed the first governance and capability rail closures, and the
extraction queue has no current-LTS actionable entries. The remaining risk is operational drift:
post-LTS material can re-enter as prompt history, mutation readiness can be overread as execution
support, capability packs can describe lowering refs without a compact registry, and long-running
agents can rely on stale coordination narration.

This change turns the next wave into bounded machine-readable contracts instead of another long
design memo.

## What Changes

In scope:

- Add a read-only deferred post-LTS pack ledger over archived extraction evidence material.
- Surface queued pack refs in the global execution capsule.
- Make mutation promotion readiness emit an explicit fail-closed promotion contract.
- Add capability runtime-plan registry and composition graph projections to capability contracts and
  readiness capsules.
- Prove the quant data-platform path through local observe/advise advice refs without target backend
  execution.
- Add bounded coordination history refs so stale or archived context remains referenced rather than
  embedded.
- Keep post-LTS backend activation machine-readable and outside current-LTS support claims.

Out of scope:

- Deleting or mutating the archived extraction evidence worktree.
- Provider execution, provider persistence, repository mutation, rollback execution, block mode, or
  auto mode promotion.
- Python 3.12-only topology or target backend execution on the current current runtime line line.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=global-execution-capsule-terminal-posture; reuse=extend;
  change=The execution capsule carries deferred extraction corpus pack refs and bounded next-wave context
  without embedding full historical state; facet:lifecycle=runtime; facet:surface=cli,schema
- `control-plane-coordination`: subject=bounded-coordination-history; reuse=extend; change=The
  coordination status payload exposes archive refs, row limits, and deep context commands instead of
  relying on growing prompt or history text; facet:lifecycle=runtime; facet:surface=schema
- `kernel`: subject=mutation-promotion-contract; reuse=extend; change=Mutation readiness emits a
  fail-closed promotion contract that separates synthetic preflight readiness from mutation
  execution support; facet:lifecycle=runtime,validation; facet:surface=schema
- `data-platform`: subject=capability-runtime-plan-registry; reuse=extend; change=Capability packs
  expose runtime-plan registry and composition graph refs, and quant profiles prove local
  observe/advise output without target backend execution; facet:lifecycle=runtime,validation;
  facet:surface=schema

## Impact

- Affected code/tests:

  - bounded extraction evidence references
  - `di_effect_tooling.repo.autonomy.execution_capsule`
  - `di_effect_tooling.repo.autonomy.coordination_status`
  - `di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight`
  - `di_effect_contracts.repo.transitions.runtime.context.capability_packs`
  - `di_effect_tooling.repo.transition_packs.readiness.projection`
  - focused unit tests for extraction evidence references, execution capsule, coordination status,
    mutation preflight, transition readiness, capability contracts, and quant profile flow

- Interfaces, migrations, or operational risks:

  - The new extraction corpus command is additive and read-only.
  - Existing readiness/capsule JSON gains additive fields only.
  - Current-LTS support remains profile, local observe/advise, proof/evidence, and projection
    closure; post-LTS backends remain deferred.

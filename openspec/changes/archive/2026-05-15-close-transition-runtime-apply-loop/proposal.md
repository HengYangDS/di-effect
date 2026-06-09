# Proposal: Close Transition Runtime Apply Loop

---

## Why

The dual-rail transition surface can already plan governance and capability profiles, but `apply`
needs an honest current-LTS closure that proves local commands and writes replayable evidence
without implying provider execution, provider persistence, mutation, rollback, block, or auto
support.

Coordination brief output also needs to stay bounded while surfacing the highest-risk next action
first, so agents do not reload stale carrier history just to decide what needs attention.

---

## What Changes

In scope:

- Add explicit local filesystem apply closure for transition profiles.
- Publish compact transition workcell payloads for governance and capability runs.
- Strengthen the quant data-platform profile preset with real local runtime-plan proof commands.
- Rank coordination brief hotset actions by escalated, reclaimable, and actionable state and expose
  `attention.next_action`.

Out of scope:

- Provider execution or provider persistence.
- Mutation, rollback, block mode, or auto mode.
- Target data-engine, scheduler, lineage, or metadata portal execution.
- Python-floor or package-topology activation beyond the current runtime line line.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `kernel`: subject=transition-runtime-apply-loop; reuse=extend; change=adds explicit local
  filesystem apply closure and compact workcell projection for current dual-rail transition runs;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema
- `data-platform`: subject=quant-data-platform-profile; reuse=extend; change=binds the quant
  scenario preset to current data/orchestration runtime-plan proof commands without claiming
  downstream engine execution; facet:lifecycle=runtime,validation; facet:surface=cli,docs
- `control-plane-coordination`: subject=coordination-hotset-attention; reuse=extend; change=keeps
  sync-state coordination briefs bounded while ranking urgent actions and projecting a concrete next
  action; facet:lifecycle=runtime,validation; facet:surface=cli

---

## Impact

- Affected code/tests:

  - `di-effect repo transition run --effect-level apply --filesystem-runtime`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/`
  - `packages/di-effect-data/src/di_effect_data/pipeline/plan/runtime_plans.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/views/coordination/`
  - `tests/unit/di_effect_tooling/repo/transition_packs/`
  - `tests/unit/di_effect_contracts/test_transition_runtime_contracts.py`
  - `tests/unit/di_effect_cli/test_control_plane_coordination_runtime.py`

- Interfaces, migrations, or operational risks:

  - Existing dry-run and advise transition runs remain side-effect-free.
  - `apply` remains blocked unless `--filesystem-runtime` is explicit.
  - Local proof commands execute from the profile runtime root and write local JSON evidence only.

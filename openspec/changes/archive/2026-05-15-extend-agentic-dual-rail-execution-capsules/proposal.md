# Proposal: extend-agentic-dual-rail-execution-capsules

---

## Why

The dev line already has long-run checkpoints, coordination briefs, transition workcells, external
governance templates, and quant capability scenarios. The remaining gap is not another narrative
plan; it is a low-token execution capsule layer that lets humans and agents continue work from
bounded facts across both governance and capability rails.

Current pain points:

- Long-running AI Chat batches can write checkpoints, but the next actor still lacks a compact
  role/proof/closeout capsule.
- Coordination truth is split across control-plane sync-state, worktrees, OpenSpec changes, and
  long-run artifacts; agents need one read-only status projection before mutation.
- Transition workcells are compact, but there is no smaller terminal handoff capsule for agentic
  continuation.
- External governance and quant capability presets need explicit metadata that says how they lower
  into the same workcell/capsule path under current pre-floor Python+ LTS constraints.

---

## What Changes

In scope:

- Extend `di-effect repo autonomy longrun` with status, next-action, and capsule views.
- Record bounded role, owner, changed path, proof, validation, closeout, blocker, assumption,
  branch, commit, and evidence-gate metadata in long-run checkpoints.
- Add a read-only `di-effect repo autonomy coordination-status` surface that summarizes worktrees,
  active OpenSpec changes, and the latest long-run checkpoint.
- Add a transition context capsule projection over controlled transition run/workcell payloads.
- Add external governance template metadata that points agents to the transition workcell capsule
  path.
- Add quant capability scenario metadata for agentic capsule use and adapter-gate clarity.

Out of scope:

- Provider execution, provider persistence, rollback, block mode, auto mode, or repository mutation
  by the new status/capsule commands.
- Replacing transition profiles, workcells, OpenSpec, task worktrees, or control-plane sync-state.
- Python 3.12-only topology or breaking the current pre-floor Python+ LTS compatibility boundary.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=bounded-agent-capsules; reuse=extend; change=Agentic
  continuation surfaces expose status, next-action, and capsule views with explicit role, proof,
  evidence, blocker, and closeout fields; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema
- `control-plane-coordination`: subject=agentic-coordination-status; reuse=extend; change=Agents can
  inspect one read-only status projection before continuing multi-worktree work;
  facet:lifecycle=runtime; facet:surface=cli,schema
- `kernel`: subject=transition-context-capsule; reuse=extend; change=Transition workcell context can
  be projected as a smaller agent-facing capsule without changing execution authority;
  facet:lifecycle=runtime; facet:surface=cli,schema
- `data-platform`: subject=quant-capability-agentic-profile; reuse=extend; change=Quant capability
  scenarios carry explicit agentic capsule and adapter-gate metadata; facet:lifecycle=runtime;
  facet:surface=schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.autonomy.longrun.*`
  - `di_effect_tooling.repo.autonomy.coordination_status`
  - `di_effect_tooling.repo.transition_packs.*`
  - `di_effect_governance.kernel.external.*`
  - command-plane registry extension for autonomy runtime
  - focused unit tests for longrun, coordination status, transition profile flow, templates, and
    external templates
  - `docs/operations/agentic-workspace.md`

- Interfaces, migrations, or operational risks:

  - Additive CLI options and one additive command only.
  - New capsule/status commands are read-only unless the existing longrun write mode is invoked.
  - Existing JSON fields and command behavior remain compatible.

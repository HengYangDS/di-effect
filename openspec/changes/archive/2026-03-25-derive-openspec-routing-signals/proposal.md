# Proposal: Derive OpenSpec Routing Signals

______________________________________________________________________

## Why

The repository already enforces the static side of OpenSpec taxonomy governance: live
capability boundary docs publish the current sub-capability registry, proposals route
modified capabilities through `primary invariant=` plus `via=`, and derived overview
output prevents a second hand-maintained capability map.

What is still missing is the dynamic feedback loop. Maintainers can route one change
correctly, but they still lack a derived view of actual routing history across active and
archived changes. That makes split or merge decisions, stale-route detection, and
cross-project reuse of the taxonomy contract more dependent on anecdotal recall than on
tracked evidence.

______________________________________________________________________

## What Changes

In scope:

- derive routing-signal snapshots from tracked OpenSpec change metadata already present in
  active and archived proposals;
- reuse the existing live taxonomy parser and proposal routing contract instead of adding a
  second manual registry for route history or category coverage;
- expose the derived routing signals through existing repository OpenSpec evidence or probe
  surfaces and update focused workflow guidance or tests accordingly.

Out of scope:

- changing the live top-level capability set or introducing new live capabilities;
- treating route frequency by itself as a hard validation failure or forcing automatic
  capability promotion;
- introducing vendor-specific workflow roots or backend-specific skill truth.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: primary invariant=capability split or merge decisions under dynamic change load must use derived routing evidence instead of anecdotal judgment; via=taxonomy-governance; change=require repository OpenSpec governance to project routing history from tracked change metadata while keeping live boundary docs as the only taxonomy truth.
- `quality`: primary invariant=OpenSpec evidence surfaces must publish routing coverage and hotspot signals without creating a second truth surface; via=evidence-thresholds; change=derive route-signal evidence from active and archived changes and expose it through existing repo-local reporting flows.

If one work item spans multiple independent primary invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [packages/di-effect-tooling/src/di_effect_tooling/repo/](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
  - [scripts/checks/](../../../../scripts/checks)
  - [scripts/maintenance/](../../../../scripts/maintenance)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [scripts/run/run_spec_toolchain_probe.py](../../../../scripts/run/run_spec_toolchain_probe.py)
  - [openspec/specs/README.md](../../../specs/README.md)
  - [skills/di-effect-openspec-workflow/](../../../../skills/di-effect-openspec-workflow)
  - [tests/unit/di_effect_tooling/](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - maintainers will gain a derived routing-signal report based on existing proposal
    metadata rather than a new hand-maintained taxonomy inventory;
  - route-signal evidence may reveal unused or overloaded sub-capabilities, but any split
    or merge remains an explicit governance decision rather than an automatic rewrite.

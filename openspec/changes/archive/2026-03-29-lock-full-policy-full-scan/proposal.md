# Proposal: Lock full policy full scan

## Why

`python -m scripts.run.run_policy --mode full` is the repository's full proof lane, but one
governed step (`RUN-95` module layout) historically retained a direct-command default that could
silently degrade execution to changed-only semantics unless an explicit env override was injected.

That gap created three conflicting truths:

- operators read `full` as repo-wide validation;
- the implementation could still materialize a changed-only step; and
- runbook and guidance text mixed lane semantics with direct-command ergonomics.

The runtime has already been hardened. This change makes the invariant normative so the proof lane,
SSOT docs, and retained evidence cannot drift again.

______________________________________________________________________

## What Changes

- Make `run_policy --mode full` a normative full-scan contract for governed proof-lane steps.
- Keep direct `RUN-95` ergonomics explicit and separate: direct invocation may still default to
  changed-only unless `DI_EFFECT_MODULE_LAYOUT_FULL=1` is set.
- Align governance, runbook, and developer guidance so they describe one consistent operator model.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: primary invariant=how proof lanes execute and compose; change=`run_policy --mode full` preserves repo-wide execution semantics for governed full-scan steps and does not silently degrade them to changed-only; facet:lifecycle=validation; facet:surface=cli,docs; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- `docs/guides/reference/repo-governance-operating-model.md`
- `docs/guides/reference/runbook-registry.md`
- `docs/guides/reference/developer-cheatsheet.md`
- [`rules/guidelines/context_rationale.md`](../../../../rules/guidelines/context_rationale.md)
- `openspec/specs/proof-lane-execution/spec.md`
- `scripts/run/run_policy.py`
- `scripts/run/policy/shared.py`
- `scripts/run/policy/execution.py`
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py`

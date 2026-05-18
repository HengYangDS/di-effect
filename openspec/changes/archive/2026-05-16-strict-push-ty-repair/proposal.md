# Proposal: strict-push-ty-repair

---

## Why

The strict branch publication proof advanced to the Python quality lane and `ty` reported type
narrowing gaps in the changed governance, autonomy, task-branch, and transition-pack surfaces. Those
surfaces were runtime-correct, but strict publication requires the static type proof to pass without
relying on broad `object` flows.

---

## What Changes

In scope:

- Narrow filesystem adapter root parameters to path-like references.
- Cast mapping values after runtime `Mapping` guards in helper functions.
- Make bounded sequence slicing generic so list element types are preserved.
- Normalize integer summary fields through a guarded conversion helper.
- Narrow selected transition pack payloads before passing them into typed explanation builders.

Out of scope:

- Changing runtime behavior, payload schema, or branch publication policy.
- Broad refactors outside the strict push `ty` diagnostics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-type-proof; reuse=extend; change=Strict push proof
  repairs keep static type narrowing aligned with canonical boundary helpers before branch
  synchronization; facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_governance.kernel.adapters.filesystem.io`
  - `di_effect_governance.kernel.external.profiles`
  - `di_effect_tooling.repo.autonomy.coordination_status`
  - `di_effect_tooling.repo.task_branch.cli.design_prep_ledger`
  - `di_effect_tooling.repo.transition_packs.explain`

- Interfaces, migrations, or operational risks:

  - Runtime behavior is intended to stay unchanged; this is a static type proof repair.

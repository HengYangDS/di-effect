# Proposal: strict-push-policy-repair

---

## Why

A strict `dev` publication proof exposed remaining governance drift after the earlier push repairs:
the `di-effect-data` package imported a declared runtime dependency that was not allowed by the
assembly contract, two task-branch modules were missing from typed module-scope ownership, and the
text-boundary proof still found direct JSON/text IO in governed runtime and test surfaces.

---

## What Changes

In scope:

- Align `di-effect-data` assembly dependency policy with its declared `di-effect-contracts`
  dependency.
- Classify task-branch preservation and design-prep ledger modules under the task-branch module
  scope and allow autonomy coordination status to consume that read-only task-branch surface.
- Replace direct JSON/text reads, writes, and best-effort bytes decoding with canonical stdlib,
  process-result, or `tests._json` helpers.
- Add the strict push policy repair spec deltas and verify the focused policy lanes before
  closeout.

Out of scope:

- Changing branch publication policy.
- Publishing `task/*` or `integration/*` branches.
- Refactoring governance runtime behavior beyond replacing direct boundary access with existing
  canonical helpers.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-policy; reuse=extend; change=Strict push proof
  repairs must satisfy canonical text/JSON and command-result boundary checks before `dev`
  synchronization; facet:surface=cli; facet:lifecycle=validation
- `package-isolation`: subject=assembly-dependency-contracts; reuse=extend; change=Package
  dependency contracts must stay aligned with declared package metadata and imported packages during
  strict publication proof; facet:surface=schema; facet:lifecycle=validation
- `repo-ontology-governance`: subject=module-dependency-contracts; reuse=extend; change=Task-branch
  module scope ownership must include concrete task-branch helper modules consumed by coordination
  surfaces; facet:surface=schema; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/assembly_dependency_contracts.toml`
  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `di_effect_governance.kernel.adapters.filesystem.io`
  - `di_effect_governance.kernel.external.profiles`
  - `di_effect_tooling.repo.task_branch.design_prep_ledger`
  - `di_effect_tooling.repo.task_branch.preservation`
  - `di_effect_tooling.repo.transition_packs.explain`
  - governance, autonomy, and transition-pack unit tests that write or parse JSON fixtures

- Interfaces, migrations, or operational risks:

  - `di-effect-data` now explicitly allows its already-declared `di-effect-contracts` runtime
    dependency in the assembly dependency contract.
  - Autonomy coordination status now has a declared module-scope edge to task-branch preservation
    helpers.
  - Runtime behavior should remain unchanged; IO and decode operations route through canonical
    helper surfaces.

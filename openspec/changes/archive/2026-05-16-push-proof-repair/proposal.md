# Proposal: push-proof-repair

---

## Why

The last strict branch-publication push proof failed on governed checks that should be steady-state
green before `dev` is synchronized. The failures were small but crossed the proof lane: a helper
read a subprocess return code directly, transition profile defaults advertised repo-owned examples
through `python -m`, and the optional package catalog still carried the previous
`di-effect-stdlib[logging]` release floor.

---

## What Changes

In scope:

- Route autonomy coordination status exit-code inspection through the canonical command-result
  accessor.
- Route extraction corpus extraction ledger exit-code inspection through the same canonical
  command-result accessor after rebasing onto the newer local `dev`.
- Route quant transition profile example proof references through the
  `di-effect repo workflow examples` command-plane surface.
- Align the shared optional package catalog for `di-effect-stdlib[logging]` with the `0.4.0` release
  train.
- Add/update focused tests for the changed proof surfaces and verify the full fast pytest lane.

Out of scope:

- Changing Git branch publication policy.
- Adding new transition scenarios or example workflow behavior.
- Changing package release semantics beyond the stale optional dependency catalog floor.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=push-proof-convergence; reuse=extend; change=Strict push proof
  repair keeps command-result access, command-plane proof references, and optional dependency
  registry metadata aligned with governed surfaces before branch synchronization; facet:surface=cli;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_core.optional._catalog.packages`
  - `di_effect_tooling.repo.autonomy.coordination_status`
  - `di_effect_tooling.repo.task_branch.extraction_ledger`
  - `di_effect_tooling.repo.transition_packs.scenarios`
  - `tests/unit/di_effect_tooling/process/commands/test_exit_code_language.py`
  - `tests/unit/di_effect_tooling/repo/test_githooks_real_files.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_templates.py`
  - `tests/unit/di_effect_adapters/observability/test_integration_registry.py`

- Interfaces, migrations, or operational risks:

  - Transition profile command references now point at the public `di-effect` command plane instead
    of direct repo-owned `python -m` example modules.
  - The optional package catalog now reports `di-effect-stdlib[logging]>=0.4.0`, matching the
    observability package metadata.

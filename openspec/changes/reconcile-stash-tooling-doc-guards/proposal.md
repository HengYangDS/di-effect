# Proposal: Reconcile Residual Stash Tooling and Docs Guards

## Why

Residual stash recovery still contains documentation, configuration, script, and test
updates that were not fully landed on `dev`. The repository also already has newer
package implementations in a few conflicting tooling modules, so applying the stash
verbatim would regress quality gates instead of restoring the missing residual work.

This change records the intended reconciliation path: recover the missing docs/config
and validation surfaces from stash, preserve already-landed package owners where they
are newer, and make the recovery auditable through normal OpenSpec gates.

## What Changes

In scope:

- Recover residual stash changes for documentation references, runbook guidance,
  example indexes, environment guidance, validation scripts, and matching tests.
- Add or retain repository validation coverage for doc import surfaces and doc-check
  planning entrypoints that were present in the stash.
- Preserve current package implementations when the stash snapshot conflicts with a
  newer landed owner that already satisfies current repository gates.

Out of scope:

- Reverting current `packages/` implementations to an older stash snapshot.
- Archiving this recovery change before the recovered stash content is fully landed.

## Capabilities

### Modified Capabilities

- `openspec-validation`: change=reconcile residual stash recovery with current gate
  expectations and require validation for doc import/reference entrypoints;
  facet:surface=docs,cli; facet:lifecycle=validation,recovery

## Impact

- Affected code/tests:
  - `scripts/checks/check_doc_imports.py`
  - `scripts/run/doc_checks_plan.py`
  - `scripts/checks/check_py36_compat.py`
  - `scripts/checks/check_handoff_recovery_contract.py`
  - `docs/guides/reference/runbook-registry.md`
  - `examples/README.md`
  - `examples/reference.md`
  - `tests/unit/scripts/test_doc_checks_plan_doc_imports.py`
  - `tests/unit/scripts/test_check_doc_imports.py`
- Interfaces, migrations, or operational risks:
  - Stash recovery must avoid regressing newer package owners while still restoring
    missing residual docs/config/script changes.

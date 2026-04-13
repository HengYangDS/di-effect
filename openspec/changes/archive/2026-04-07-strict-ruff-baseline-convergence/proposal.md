# Proposal: Strict Ruff Baseline Convergence

______________________________________________________________________

## Why

The repository's strict quality audit lane drifted on the tracked Ruff strict
baseline after the previous cleanup landed on `dev`. This task only needs to
refresh the strict Ruff baseline and keep full-policy closure from widening into
unrelated whole-repo docstring debt when the current diff contains no eligible
Python targets.

Without a tracked change, the repair blocks on OpenSpec governance even after
the strict audit lane and local policy routing are corrected.

______________________________________________________________________

## What Changes

In scope:

- Refresh `rules/lint/baselines/ruff-strict-baseline.json` through the existing
  strict-audit refresh surface.
- Keep `run_policy --mode full` from falling back to repo-wide `pydoclint` when
  diff scope is available but resolves no eligible Python targets.
- Add regression coverage for the full-mode pydoclint step selection.
- Normalize the policy-blocking local YouTrack README path reference so full
  policy no longer links to an untracked local override file.
- Refresh generated repository artifacts required for policy closure after
  adding the tracked change and touched code.

Out of scope:

- Repository-wide pydoclint cleanup.
- Changing standalone `scripts.run.run_pydoclint` default CLI semantics.
- Broad changes to other strict quality baseline artifacts.
- Any remote publication or non-local branch workflow changes.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=strict Ruff baseline drift MUST converge through the
  canonical strict-audit refresh surface and leave the strict audit lane green
  without unrelated baseline churn
- `proof-lane-execution`: change=full policy MUST reuse available diff scope
  for `pydoclint` step selection and MUST NOT fall back to repo-wide docstring
  lint when the resolved diff contains no eligible Python targets

If one work item spans multiple independent live capability invariants, split it
into separate changes or separately classified change units before
implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `rules/lint/baselines/ruff-strict-baseline.json`
  - `scripts/run/policy/python_steps.py`
  - `tests/unit/scripts/test_run_policy_steps_scope.py`
  - `tools/youtrack/README.md`
  - `docs/_generated/quality_tooling_inventory.md`
  - `docs/_meta/catalog.json`
  - generated local artifacts under `var/artifacts/`

- Interfaces, migrations, or operational risks:

  - `run_policy --mode full` now skips the `pydoclint` step when diff scope is
    available and resolves no eligible Python targets.
  - Standalone `python -m scripts.run.run_pydoclint` fallback behavior stays
    unchanged.
  - Validation remains strict-audit refresh plus `run_policy --mode full`.

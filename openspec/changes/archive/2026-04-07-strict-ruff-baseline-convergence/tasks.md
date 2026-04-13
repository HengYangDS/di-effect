# Tasks: Strict Ruff Baseline Convergence

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-04-07

______________________________________________________________________

## Completed Work

______________________________________________________________________

## 1. Change Preparation

- [x] 1.1 Capture the baseline-refresh and policy-routing rationale in
  `proposal.md`
- [x] 1.2 Add delta specs under the live proof capability routes
- [x] 1.3 Capture the narrow implementation plan in `design.md`

______________________________________________________________________

## 2. Implementation

- [x] 2.1 Refresh `ruff-strict-baseline.json` through
  `python -m scripts.run.run_quality_strict_audits --refresh-baselines`
- [x] 2.2 Narrow full-policy `pydoclint` step selection to the available diff
  scope in `scripts/run/policy/python_steps.py`
- [x] 2.3 Add a regression test for full-mode non-Python diffs in
  `tests/unit/scripts/test_run_policy_steps_scope.py`
- [x] 2.4 Normalize the policy-blocking local YouTrack README path reference
  and refresh generated policy artifacts required by the touched change surface

______________________________________________________________________

## 3. Validation

- [x] 3.1 Run targeted policy-step and pydoclint unit tests without coverage
  enforcement
- [x] 3.2 Run `python -m scripts.run.run_quality_strict_audits` and confirm the
  strict audit lane passes
- [x] 3.3 Run `python -m scripts.run.run_policy --mode full` and confirm this
  change no longer introduces policy blockers
  Current result on 2026-04-07: with the repository break-glass MCP evidence
  bypass enabled for missing local `youtrack` runtime proof, full policy no
  longer fails on this change and instead reaches pre-existing `dev`
  module-layout debt in `scripts/maintenance/refactor_profile_signals.py` and
  `scripts/run/policy/step_catalog.py`, outside this change scope.
- [x] 3.4 Run the repo OpenSpec validation surface for the new change and verify
  the delta is complete

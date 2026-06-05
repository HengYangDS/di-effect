# Proposal: Pipeline Property Healthcheck Stability

---

## Why

The maintainer direct-push pre-push changed-test lane can include property tests. Some pipeline
property tests generated unique step names through filtered text values, which can trip Hypothesis
`too_slow` health checks under broad changed-test runs.

---

## What Changes

In scope:

- Generate unique pipeline step names from a bounded size mapped to stable names.
- Preserve the cycle-validation and unknown-edge assertions and property-test coverage.
- Record the changed-test proof expectation in `proof-lane-execution`.

Out of scope:

- Changing pipeline validation semantics.
- Suppressing Hypothesis health checks for the failing property.
- Changing changed-test target selection.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=pipeline-property-healthcheck-stability; reuse=extend;
  change=Require changed-test property generators to avoid avoidable Hypothesis slow-generation
  health-check failures in governance-critical publication lanes; facet:lifecycle=validation;
  facet:surface=cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `tests/property/di_effect_data/test_pipeline_properties.py`
  - `di-effect test changed`

- Interfaces, migrations, or operational risks:

  - No runtime behavior change.

# Proposal: remove-ruff-advisory-passthroughs

---

## Why

Changed-scope policy reached convergence-shape validation and found strict Ruff advisory helpers
that only forwarded to canonical token and rule resolvers. Those private passthroughs added no
policy, validation, or payload behavior, so they weakened the repository's direct-canonical-call
discipline.

This change removes the redundant helpers and keeps strict Ruff advisory execution on the existing
canonical resolver functions.

---

## What Changes

In scope:

- Replace private strict Ruff advisory passthrough helper calls with direct canonical resolver
  calls.
- Remove the now-unused private passthrough helper definitions.

Out of scope:

- Changing Ruff advisory selectors, budgets, report paths, or summary semantics.
- Changing convergence-shape budgets or policy detection rules.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-ruff-advisory-convergence-shape; reuse=extend;
  change=strict Ruff advisory proof execution calls canonical token and rule resolvers directly
  instead of retaining private passthrough helpers; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.docs.quality.strict.modes.ruff`
  - `di-effect test run --no-coverage --no-report --pytest-args
    tests/unit/di_effect_tooling/docs/quality/test_strict_audits_ruff.py`

- Interfaces, migrations, or operational risks:

  - No external interface change is intended; strict Ruff advisory reports and summaries keep the
    same arguments and artifact paths.

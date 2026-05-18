# Proposal: strict-push-changed-tests-repair

---

## Why

Strict branch publication reached the changed-tests fast lane and exposed two regressions: a timed
command result was still inspected directly, and an ISO parser test could leave a cached fake parser
for subsequent temporal casting tests. The repair should keep changed tests deterministic while
preserving the governed command-result boundary.

---

## What Changes

In scope:

- Route design-prep ledger timed command exit and stdout access through canonical result accessors.
- Clear the cached ISO parser in a `finally` block in the dateutil preference test.
- Narrow the touched casting test assertions for static type checks.

Out of scope:

- Changing design-prep ledger behavior.
- Changing casting runtime semantics or optional dependency selection.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-changed-tests; reuse=extend; change=Strict push
  changed-tests repairs preserve canonical process result access and deterministic temporal parser
  cache isolation; facet:surface=cli; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.task_branch.design_prep_ledger`
  - `tests/unit/di_effect_stdlib/test_casting.py`

- Interfaces, migrations, or operational risks:

  - No runtime behavior change is intended; the ledger still returns empty output for failed git
    probes and stdout for successful probes.

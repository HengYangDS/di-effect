# Design: Semantic naming exception liveness

______________________________________________________________________

## Context

The first semantic naming pass introduced a path-scoped exception registry so historical filenames
would stop acting as precedent. That solved the prevention side, but the treatment side still had a
gap: once an exception is registered, nothing forced the entry to stay live, exact, or removable.

Without a liveness check, the registry can drift in three ways:

- the path disappears but the exception remains;
- the file is renamed and the registered token or shell no longer appears; or
- the file still violates naming policy, but the exception declaration no longer matches the full
  set of current tokens or shells.

______________________________________________________________________

## Decisions

### Validate exception existence

The semantic naming gate now fails when an exception path no longer exists. This prevents the debt
ledger from keeping dead rows after a rename, split, or deletion.

### Validate exception necessity

The gate re-evaluates each exception target without waivers. If the current path no longer triggers
semantic naming violations, the exception is stale and must be removed.

### Validate exact coverage

The gate compares the current filename or change slug against the declared token and pattern set.
Declared tokens or patterns that no longer appear are stale. Current hits that are not declared mean
the exception is incomplete and must be tightened before the path can remain exempt.

### Publish retirement sequencing outside the policy file

The exception registry stays machine-readable and minimal. Retirement prioritization lives in a
separate evidence document so remediation planning does not bloat the policy surface itself.

______________________________________________________________________

## Validation

- `python -m scripts.checks.check_non_semantic_naming`
- `python -m pytest tests/unit/scripts/test_check_non_semantic_naming.py -q --no-cov`
- `python -m scripts.checks.check_openspec_change_completeness`
- `openspec validate --changes`

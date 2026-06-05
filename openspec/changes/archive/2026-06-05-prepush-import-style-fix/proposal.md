# Proposal: Pre-push Import Style Fix

---

## Why

The pre-push full policy gate failed after changed tests passed because a package-import contract
test bound a concrete module namespace through its parent package:
`from di_effect_tooling.repo.package.boundaries.imports import discovery as import_discovery`.

That shape violates the active import-style rule. Module namespaces must be imported through the
full concrete module path so tests do not preserve projection-style imports that production code is
forbidden to use.

## What Changes

In scope:

- Update the failing test import to the concrete module-path form.
- Add proof-baseline coverage that policy contract tests obey the same module namespace import rule.

Out of scope:

- Relaxing the import-style checker.
- Adding compatibility aliases or projection modules.
- Broad import churn outside the failing pre-push finding.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=module-namespace-import-style-tests; reuse=extend; change=Policy
  contract tests must bind concrete module namespaces through full module paths;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local

## Impact

- `tests/unit/di_effect_tooling/repo/policy/contracts/test_package_imports.py`
- `openspec/specs/proof-baseline/spec.md`

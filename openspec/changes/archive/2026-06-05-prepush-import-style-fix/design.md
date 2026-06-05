# Design: Pre-push Import Style Fix

---

## Context

The existing proof-baseline contract already rejects
`from package.subpackage import module as alias` when the alias binds a module namespace. The failed
pre-push run showed the test suite itself had one remaining violation in a policy contract test.

## Decision

Keep the checker strict and update the test to use:

```python
import di_effect_tooling.repo.package.boundaries.imports.discovery as import_discovery
```

The symbol import from the same module remains valid because the import-style rule distinguishes
module namespace bindings from symbol imports.

## Alternatives Rejected

- Relax the checker for tests: rejected because tests are explicitly governed by the proof-baseline
  import-style contract.
- Add a helper alias module: rejected because it would create a projection surface solely to
  preserve a forbidden import form.

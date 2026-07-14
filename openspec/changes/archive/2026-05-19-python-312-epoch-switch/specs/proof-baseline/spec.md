# proof-baseline Spec Delta

## REMOVED Requirements

### Requirement: Python Runtime Ruff Modernization Exceptions

- Reason: The Python 3.12 epoch switch removes active current-runtime-safe modernization constraints
  and py37 subprocess rewrite exceptions from strict proof-baseline governance.
- Migration: Use `Strict Ruff Modernization Respects Python 3.12 Epoch` and its Python 3.12-safe
  scenarios as the current proof baseline. The removed scenario titles were
  `current-runtime-safe modernization remains enforced` and
  `py37 subprocess rewrites remain subordinate to runtime-floor policy`.

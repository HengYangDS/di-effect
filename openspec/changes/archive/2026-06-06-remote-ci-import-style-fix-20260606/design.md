# Design: Remote CI Import Style Fix

---

## Context

The import-style checker allows symbol imports such as `from package.module import Symbol`, but
module namespace bindings must use full module imports. Remote CI caught four OpenSpec audit imports
that used `from di_effect_tooling.repo.openspec_spec.control_plane_audit import residual`.

## Decision

Bind the residual module with:

```python
import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
```

This keeps caller code unchanged while making the imported module authority explicit. No wrapper or
alias surface is introduced.

## Proof

Focused proof uses:

- `di-effect repo policy check imports style --changed-only`
- focused control-plane audit unit tests
- changed-scope policy gates

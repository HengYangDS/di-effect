# 15. Migration guidance

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_ECOSYSTEM_PLAN.md](../01_ECOSYSTEM_PLAN.md)

Mapping guideline:

- Runtime + semantics -> di-effect-core
- Utilities -> di-effect-stdlib
- Field functionality -> di-effect-core contracts (no facade)
- Prior effect variants -> deprecated or moved to experimental/compat package

Compatibility policy:

- No re-export shims. Migrations update import paths directly to the owning package (for example
  `di_effect_compat.*`).

---

---
Status: stable
Date: 2026-04-14
---

# Migration guidance

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Mapping guideline:

- Runtime + semantics -> di-effect-core
- Utilities -> di-effect-stdlib
- Field functionality -> di-effect-core contracts (no facade)
- Prior effect variants -> retired or moved to the package that owns their semantics

Compatibility policy:

- No forwarding-only layers. Migrations update import paths directly to stdlib, third-party
  packages, or the concrete `di_effect_*` package that owns the behavior.

---
Status: stable
Date: 2026-04-14
---

# Migration guidance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Mapping guideline:

- Runtime + semantics -> di-effect-core
- Utilities -> di-effect-stdlib
- Field functionality -> di-effect-core contracts (no facade)
- Prior effect variants -> deprecated or moved to experimental/python portability package

Compatibility policy:

- No forwarding-only layers. Migrations update import paths directly to the owning package (for
  example `di_effect_foundation.*`).

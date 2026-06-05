---
Status: stable
Date: 2026-04-14
---

# Monorepo Layout

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Suggested layout:

```text
packages/
  di-effect-core/
  di-effect-stdlib/
  di-effect-tooling/
  di-effect-data/
  di-effect-test/
  di-effect-observability/
  ... (other extensions)
docs/
examples/
tests/
packages/di-effect-tooling/src/di_effect_tooling/repo/commands/ (see guides/reference/runbook-registry.md)
```

Core documentation embeds final design documents under docs/ for SSOT.

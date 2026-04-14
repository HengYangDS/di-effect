---
Status: stable
Date: 2026-04-14
---

# Monorepo Layout

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

Suggested layout:

```text
packages/
  di-effect-core/
  di-effect-stdlib/
  di-effect-tooling/
  di-effect-data/
  di-effect-stdlib (validators)/
  di-effect-core (runtime.async_)/
  di-effect-test/
  di-effect-observability/
  ... (other extensions)
docs/
examples/
tests/
scripts/ (see guides/reference/runbook-registry.md)
```

Core documentation embeds final design documents under docs/ for SSOT.

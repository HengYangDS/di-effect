# Monorepo Layout

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../01_ECOSYSTEM_PLAN.md)

Suggested layout:

```text
packages/
  di-effect-core/
  di-effect-stdlib/
  di-effect-tooling/
  di-effect-data/
  di-effect-validators/
  di-effect-async/
  di-effect-test/
  di-effect-observability/
  ... (other extensions)
docs/
examples/
tests/
scripts/ (see guides/reference/05_RUNBOOK_REGISTRY.md)
```

Core documentation embeds final design documents under docs/ for SSOT.

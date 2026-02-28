# 13. Monorepo Layout

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_ECOSYSTEM_PLAN.md](../01_ECOSYSTEM_PLAN.md)

Suggested layout:

```text
packages/
  di-effect-core/
  di-effect-stdlib/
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

---

---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Scope and Inputs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)
- Scope: di-effect-core ADRs (ADR-001 to ADR-033) plus extension boundary ADRs (ADR-034 to ADR-035)
  for pipeline/orchestration alignment with core and guides.
- Inputs (local):

  - [ADR Index (di-effect-core)](../../adr-index.md) (ADR-001 through ADR-035)
  - [ADR: Dependency Map - di-effect-core](../../adr-dependency-map.md)
  - `docs/architecture/*`
  - `docs/guides/*` (including `docs/guides/data-platform/*`)
  - [Policy DSL - Metadata Keys][ref-1] (documentation mirror generated from the policy registry)
  - [Data Platform Guide](../../../guides/data-platform/README.md),
    [Data Platform Overview](../../../guides/data-platform/data-platform-overview.md),
    [Data Platform DSL](../../../guides/data-platform/dsl.md), and
    [Data Platform Adapters](../../../guides/data-platform/adapters.md) (intended human-facing
    DSL/orchestration source)
  - [Enterprise Positioning][ref-2] (app-layer minimization patterns)
  - [Code Examples](../../../guides/usage/code-examples.md) (minimal app workflow exemplars)
  - [Ecosystem Plan (Monorepo + Extensions)][ref-3]

- Historical references (external, non-SSOT):

  - Prior Field implementation (capability mapping context)
  - Field design analysis notes (prior)
  - Historical dependency capability analysis
  - Historical dependency integration ADRs
  - ADR round-1 decision notes
  - ADR snapshot (2026-01-26)

[ref-1]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
[ref-2]: ../../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-3]: ../../../planning/archive/eco-001-ecosystem-plan.md

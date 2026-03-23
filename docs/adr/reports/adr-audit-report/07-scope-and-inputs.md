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
  - Policy DSL - Metadata Keys in `guides/data-platform/appendix.md` (documentation mirror
    generated from the policy registry)
  - `guides/data-platform/README.md`, `00_INTRO/02_OVERVIEW.md`, `dsl.md`, `adapters.md`
    (intended human-facing DSL/orchestration source)
  - `guides/usage/enterprise-positioning.md` (app-layer minimization patterns)
  - `guides/usage/code-examples.md` (minimal app workflow exemplars)
  - [Ecosystem Plan (Monorepo + Extensions)](../../../planning/ecosystem/01-ecosystem-plan.md)

- Historical references (external, non-SSOT):

  - Prior Field implementation (capability mapping context)
  - Field design analysis notes (prior)
  - Historical dependency capability analysis
  - Historical dependency integration ADRs
  - ADR round-1 decision notes
  - ADR snapshot (2026-01-26)

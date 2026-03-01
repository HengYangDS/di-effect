# ADR Audit Report: Scope and Inputs

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [ADR: Audit Report - di-effect-core End State](../ADR_AUDIT_REPORT.md)

- Scope: di-effect-core ADRs (ADR-001 to ADR-033) plus extension boundary ADRs (ADR-034 to ADR-035)
  for pipeline/orchestration alignment with core and guides.

- Inputs (local):

  - [ADR Index (di-effect-core)](../../ADR_INDEX.md) (ADR-001 through ADR-035)
  - [ADR: Dependency Map - di-effect-core](../../ADR_DEPENDENCY_MAP.md)
  - `docs/ssot/core/*`
  - `docs/ssot/guides/*` (including `docs/ssot/guides/data-platform/*`)
  - Policy DSL - Metadata Keys in `guides/data-platform/90_APPENDIX.md` (documentation mirror
    generated from the policy registry)
  - `guides/data-platform/README.md`, `00_INTRO/02_OVERVIEW.md`, `01_DSL.md`, `03_ADAPTERS.md`
    (intended human-facing DSL/orchestration source)
  - `guides/usage/03_ENTERPRISE_POSITIONING.md` (app-layer minimization patterns)
  - `guides/usage/01_CODE_EXAMPLES.md` (minimal app workflow exemplars)
  - [Ecosystem Plan (Monorepo + Extensions)](../../../planning/00/01_ECOSYSTEM_PLAN.md)

- Historical references (external, non-SSOT):

  - Prior Field implementation (capability mapping context)
  - Field design analysis notes (prior)
  - Historical dependency capability analysis
  - Historical dependency integration ADRs
  - ADR round-1 decision notes
  - ADR snapshot (2026-01-26)

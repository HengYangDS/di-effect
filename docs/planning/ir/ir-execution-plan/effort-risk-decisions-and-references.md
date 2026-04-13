# Effort, Risk, Decisions, and References

- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](../ir-001-execution-plan.md)

## Effort, Timeline, and Resourcing (Post Month 1)

Assumptions:

- Stage 0-1 is already implemented in the current codebase.
- Stage `adapter_enablement` starts with one engine target (DuckDB or Polars), not both.
- Stage `cross_language_canonicalization` (Rust/DataFusion) remains optional and can start after
  `governance_consistency`.

Estimated effort ranges (one iteration, excluding reruns from parity regressions):

| Stage                             | Target Duration | Team Size | Notes                                              |
| --------------------------------- | --------------- | --------- | -------------------------------------------------- |
| `adapter_enablement`              | 2-4 weeks       | 1-2 eng   | Adapter contract, IR-first runner, parity harness. |
| `governance_consistency`          | 2-3 weeks       | 1-2 eng   | Governance gates, parity matrix, lineage mapping.  |
| `cross_language_canonicalization` | 4-8 weeks       | 2-3 eng   | Rust canonicalizer, FFI, DataFusion adapter.       |
| `manifest_migration`              | 2-4 weeks       | 1-2 eng   | Manifest schema + migration tooling.               |
| `conformance_optimization`        | 6-12 weeks      | 2-4 eng   | Conformance suite + physical optimization passes.  |

Critical path (`adapter_enablement` -> `conformance_optimization`) typically spans 4-7 months with
2-3 engineers, assuming no engine swap midstream and parity regressions are contained.

Primary cost drivers:

- Parity and governance test coverage expansion.
- Cross-language canonicalization and FFI hardening (`cross_language_canonicalization`).
- Conformance suite and optimizer regression checks (`conformance_optimization`).

______________________________________________________________________

## Risk Register (Plan-Specific)

| Risk                                                         | Impact                               | Mitigation                                                        |
| ------------------------------------------------------------ | ------------------------------------ | ----------------------------------------------------------------- |
| Parity drift between prior and IR-first paths                | Incorrect outputs and loss of trust  | Enforce parity harness before enabling IR-first by default.       |
| Engine-specific semantics leak into IR                       | Hard-to-port IR and governance drift | Keep IR logical; translate at adapter boundary only.              |
| Substrait subset expansion without tests                     | Regression and audit gaps            | Gate subset changes behind parity and audit tests.                |
| FFI boundary instability (`cross_language_canonicalization`) | Integration churn                    | Keep Rust optional until hash parity is stable.                   |
| Governance enforcement too early                             | Blocked pipelines                    | Stage enforcement after `governance_consistency` parity coverage. |

______________________________________________________________________

## Open Decisions

- Final engine target for `adapter_enablement` (DuckDB or Polars) based on workload fit.
- Substrait logical subset definition for full encoding (`cross_language_canonicalization` /
  `conformance_optimization`).
- Governance lineage system of record for audit linkage.

______________________________________________________________________

## References

- [ADR-037](../../../adr/accepted/adr-037-ir-foundation-and-audit-envelope.md)
- [Data Platform - Spec/Plan/Runner
  Architecture](../../../guides/data-platform/spec-plan-runner.md)
- [IR Execution Architecture](../../../guides/data-platform/ir-execution-architecture.md)

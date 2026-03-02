# Effort, Risk, Decisions, and References

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit
  Envelope)](../01_IR_EXECUTION_PLAN.md)

---

## Effort, Timeline, and Resourcing (Post Month 1)

Assumptions:

- Phase 0-1 already implemented in the current codebase.
- Phase 2 starts with one engine target (DuckDB or Polars), not both.
- Phase 4 Rust/DataFusion work is optional and can be staged after Phase 3.

Estimated effort ranges (one iteration, excluding reruns from parity regressions):

| Phase | Target Duration | Team Size | Notes                                              |
| ----- | --------------- | --------- | -------------------------------------------------- |
| 2     | 2-4 weeks       | 1-2 eng   | Adapter contract, IR-first runner, parity harness. |
| 3     | 2-3 weeks       | 1-2 eng   | Governance gates, parity matrix, lineage mapping.  |
| 4     | 4-8 weeks       | 2-3 eng   | Rust canonicalizer, FFI, DataFusion adapter.       |
| 5     | 2-4 weeks       | 1-2 eng   | Manifest schema + migration tooling.               |
| 6     | 6-12 weeks      | 2-4 eng   | Conformance suite + physical optimization passes.  |

Critical path (Phase 2 -> 6) typically spans 4-7 months with 2-3 engineers, assuming no engine swap
midstream and parity regressions are contained.

Primary cost drivers:

- Parity and governance test coverage expansion.
- Cross-language canonicalization and FFI hardening (Phase 4).
- Conformance suite and optimizer regression checks (Phase 6).

---

## Risk Register (Plan-Specific)

| Risk                                          | Impact                               | Mitigation                                                  |
| --------------------------------------------- | ------------------------------------ | ----------------------------------------------------------- |
| Parity drift between prior and IR-first paths | Incorrect outputs and loss of trust  | Enforce parity harness before enabling IR-first by default. |
| Engine-specific semantics leak into IR        | Hard-to-port IR and governance drift | Keep IR logical; translate at adapter boundary only.        |
| Substrait subset expansion without tests      | Regression and audit gaps            | Gate subset changes behind parity and audit tests.          |
| FFI boundary instability (Phase 4)            | Integration churn                    | Keep Rust optional until hash parity is stable.             |
| Governance enforcement too early              | Blocked pipelines                    | Stage enforcement after Phase 3 parity coverage.            |

---

## Open Decisions

- Final engine target for Phase 2 (DuckDB or Polars) based on workload fit.
- Substrait logical subset definition for full encoding (Phase 4/6).
- Governance lineage system of record for audit linkage.

---

## References

- [ADR-037](../../../adr/current/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md)
- [Data Platform - Spec/Plan/Runner
  Architecture](../../../guides/data-platform/13_SPEC_PLAN_RUNNER.md)
- [IR Execution Architecture](../../../guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md)

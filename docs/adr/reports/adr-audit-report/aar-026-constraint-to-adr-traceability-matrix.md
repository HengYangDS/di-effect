---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Constraint to ADR Traceability Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Primary owner is listed first; secondary references follow when the relevant scope requires it.

| Invariant                                      | SSOT ADR(s)                                                                                                                                                                             |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Single runtime engine                          | ADR-002                                                                                                                                                                                 |
| Explicit error boundaries                      | ADR-028, ADR-023, ADR-004                                                                                                                                                               |
| Immutable core structures                      | ADR-001, ADR-029                                                                                                                                                                        |
| Thread safety is explicit                      | ADR-012                                                                                                                                                                                 |
| Concurrency is explicit                        | ADR-010, ADR-014                                                                                                                                                                        |
| Extensibility via hooks                        | ADR-027, ADR-011                                                                                                                                                                        |
| Observability data-only                        | ADR-011                                                                                                                                                                                 |
| Minimal core dependencies                      | ADR-020, ADR-032                                                                                                                                                                        |
| Reuse-first                                    | ADR-020, ADR-025                                                                                                                                                                        |
| Curated dependencies (no zero-dep)             | ADR-020, ADR-029, ADR-025                                                                                                                                                               |
| Keying consistency                             | ADR-030                                                                                                                                                                                 |
| Scope correctness                              | ADR-005                                                                                                                                                                                 |
| Lifecycle cleanup                              | ADR-005 (update)                                                                                                                                                                        |
| Testability                                    | ADR-020 (update)                                                                                                                                                                        |
| Application simplicity                         | ADR-002 (update)                                                                                                                                                                        |
| App-layer minimization                         | ADR-020 (update), ADR-002 (update)                                                                                                                                                      |
| Readability and maintainability                | ADR-020 (update)                                                                                                                                                                        |
| Flexibility and extensibility                  | ADR-020, ADR-027                                                                                                                                                                        |
| Integration readiness                          | ADR-025, ADR-020 (update)                                                                                                                                                               |
| Performance and rigor                          | ADR-022, ADR-023, ADR-013                                                                                                                                                               |
| Diagnostics and debuggability                  | ADR-007 (update), ADR-018                                                                                                                                                               |
| Compatibility and public import path           | ADR-032, ADR-008, ADR-029                                                                                                                                                               |
| Orchestration boundary                         | ADR-020 (update)                                                                                                                                                                        |
| Deterministic compilation                      | ADR-013                                                                                                                                                                                 |
| Pipeline spec immutability and metadata schema | ADR-034                                                                                                                                                                                 |
| Pipeline graph separation                      | ADR-034                                                                                                                                                                                 |
| Deterministic adapter exports                  | ADR-035                                                                                                                                                                                 |
| Policy precedence and conflict resolution      | ADR-035                                                                                                                                                                                 |
| Metadata governance                            | ADR-034 (schema) + ADR-035 (validation/precedence) + policy registry (SSOT) + [Policy DSL - Metadata Keys](../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys) mirror |
| No duplicate runtime surfaces                  | ADR-031                                                                                                                                                                                 |
| Functional abstraction boundary                | ADR-003, ADR-017                                                                                                                                                                        |

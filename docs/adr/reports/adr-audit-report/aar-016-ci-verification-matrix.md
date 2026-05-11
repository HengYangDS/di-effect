---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: CI Verification Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

| Gate                                       | Signal                                                                                                                                                                                | Tooling                                                  |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Laws                                       | Property tests for Result and Effect                                                                                                                                                  | pytest + hypothesis                                      |
| Coverage                                   | Line >= 95%, branch >= 90%                                                                                                                                                            | pytest-cov                                               |
| Performance                                | Hot path and thread-safe budgets                                                                                                                                                      | performance checks                                       |
| Python Portability                         | Python 3.6-3.13 matrix                                                                                                                                                                | tox                                                      |
| Concurrency correctness                    | ThreadSafeInjector and AsyncInjector resolve under contention without duplicate singleton creation                                                                                    | pytest                                                   |
| Boundary integrity                         | No core imports from di-effect-stdlib or extensions; no core forwarding surfaces                                                                                                      | static import scan                                       |
| API boundaries                             | No Draft dependency in Accepted ADRs                                                                                                                                                  | ADR audit script                                         |
| Superseded ADR references                  | No superseded ADRs referenced as SSOT without annotation                                                                                                                              | [SSOT-05](../../../guides/reference/runbook-registry.md) |
| Functional boundary                        | No FP adapter modules or typeclass machinery in core                                                                                                                                  | static import scan                                       |
| Data-only diagnostics                      | No print or logging side effects in core                                                                                                                                              | static scan                                              |
| Metadata validation (extensions)           | Policy keys, schema, and profile requirements validated in CI (strict mode); policy registry is SSOT; Policy DSL - Metadata Keys is the mirror; optional export validation if present | [SSOT-11](../../../guides/reference/runbook-registry.md) |
| Optional export generation (extensions)    | Machine-readable export derived from the policy registry for tooling (optional)                                                                                                       | [SSOT-12](../../../guides/reference/runbook-registry.md) |
| Pipeline determinism (extensions)          | Spec build/compile determinism                                                                                                                                                        | pytest                                                   |
| Deterministic export ordering (extensions) | Stable export ordering and identifiers                                                                                                                                                | pytest                                                   |
| Adapter parity (extensions)                | Local Injector parity with orchestrator exports                                                                                                                                       | pytest                                                   |

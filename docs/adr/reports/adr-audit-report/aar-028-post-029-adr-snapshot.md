---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Post-029 ADR Snapshot

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

| ADR                                              | Scope     | Decision focus                                                                                                                | Status   |
| ------------------------------------------------ | --------- | ----------------------------------------------------------------------------------------------------------------------------- | -------- |
| ADR-030: Dependency Key Policy                   | Core      | DepKey = TypeKey or NameKey, alias rules, Path normalization                                                                  | Accepted |
| ADR-031: Field Capability Absorption (No Facade) | Core      | Absorb Field capabilities into core contracts; remove facade; breaking change                                                 | Accepted |
| ADR-032: Compatibility Base Boundary             | Global    | `di-effect-compat` split; no core re-exports                                                                                  | Accepted |
| ADR-033: Dependency Cycle Policy                 | Core      | Cycle timing, Lazy[T] semantics, deterministic failure behavior                                                               | Accepted |
| ADR-034: Pipeline DSL Specification              | Extension | PipelineSpec/StepSpec, metadata schema, validation mode, graph separation, compile to core                                    | Accepted |
| ADR-035: Orchestration Adapter Contract          | Extension | Adapter mapping, policy precedence/conflict rules, runtime context normalization, parity tests, deterministic export ordering | Accepted |

All ADRs are authored in English and follow the [ADR Template](../../templates/adr-template.md).

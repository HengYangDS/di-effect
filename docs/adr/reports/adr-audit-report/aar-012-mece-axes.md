---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: MECE Axes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

1. **Semantics**: Result algebra, error channel policy, operators.
1. **Architecture**: five-layer model, core types, contracts.
1. **Concurrency and execution model**: async vs sync, parallelism, thread-safety.
1. **Identity and Graph**: dependency keys, graph export, cycle rules.
1. **Lifecycle**: scope model, cache behavior, cleanup protocols.
1. **Compatibility and dependency policy**: backports, backends, curated dependencies, optional
   extras, Python version range.
1. **Observability**: hooks taxonomy, payload contracts, extension boundaries.

**Continued**:

1. **Ecosystem boundary**: core vs di-effect-stdlib vs compat vs extensions.
1. **Quality and usability**: testability contract and minimal app-facing surface.
1. **Evolvability**: readability, maintainability, flexibility, extensibility constraints.
1. **Integration and policy governance**: adapter contracts, metadata governance/validation, optional
   dependencies, ecosystem alignment, DSL and orchestration boundaries.
1. **Functional boundary**: Result/Effect in core, FP adapters in extensions only.

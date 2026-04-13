# Executive Summary and Goals

- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](../ir-001-execution-plan.md)

## Executive Summary

This plan delivers a minimal, audit-grade IR foundation in under one month with mandatory IR
emission. It introduces Pipeline IR + Substrait logical IR, a mandatory audit envelope, and
CAS-backed artifacts, while keeping core runtime semantics unchanged as adapters adopt IR
consumption.

Key outcomes in the first month:

- Stable IR artifacts with deterministic hashing.
- Audit envelope enforced on all runs.
- Substrait logical IR generation for SQL steps.

______________________________________________________________________

## Goals

- Establish Pipeline IR as the canonical semantic artifact.
- Introduce Substrait logical IR for relational steps.
- Use CAS (content-addressable storage) for immutable IR artifacts and audit replay.
- Enforce audit envelope fields across execution paths.
- Enforce IR emission across compile and export paths.

CAS stores IR payloads by their hash to guarantee immutable, deduplicated artifacts and stable audit
replay.

______________________________________________________________________

## Non-goals

- Replacing core runtime semantics (Result/Effect/Computation/Injector).
- Delivering full physical-plan optimization.
- Forcing DolphinDB to execute Substrait directly.

______________________________________________________________________

## Dependencies

- [ADR-037](../../../adr/accepted/adr-037-ir-foundation-and-audit-envelope.md) (IR foundation and
  audit envelope).
- [ADR-034](../../../adr/accepted/adr-034-pipeline-dsl-specification.md) (Pipeline DSL contract).
- [ADR-035](../../../adr/accepted/adr-035-orchestration-adapter-contract.md) (Adapter parity rules).
- Policy registry SSOT:
  [`di_effect_data/pkgdata/policy/registry.toml`](../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml).

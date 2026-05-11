# Proposal: Adapter Enablement Stage of IR Execution Plan

## Why

As defined in ADR-037 and the IR Execution Plan, the data platform requires a deterministic
Intermediate Representation (IR) substrate to enable cross-engine execution (Python/DuckDB/Polars)
and audit-grade governance. The 'adapter_enablement' stage is the critical foundation for delivering
IR-first pipeline execution.

---

---

## What Changes

- Introduction of Pipeline IR and Audit Envelope primitives in `di-effect-core`.
- Implementation of the IR-first runner contract in `di-effect-data`.
- Delivery of initial Substrait-to-engine translation rules for SQL steps.
- Establishment of a Parity Harness to verify result equality between historical and IR-first
  runners.

---

---

## Background

The project is transitioning from dispersed toolchain logic to a unified subject-transition kernel.
A standardized IR allows us to decouple pipeline semantics from physical execution engines.

---

---

## Capabilities

### New Capabilities

- `pipeline-ir`: subject=ir-foundation; reuse=new; primary invariant=The Pipeline IR is the single
  source of truth for execution topology and metadata.; reason=Enable engine-agnostic pipeline
  representation.

### Modified Capabilities

- `kernel`: subject=governance-audit; reuse=extend; change=Add support for mandatory IR emission and
  audit envelope wrapping in core runtime transitions.; facet:surface=cli;
  facet:lifecycle=validation
- `proof-lane-execution`: subject=validation-parity; reuse=extend; change=Add Parity Harness for
  verifying IR-first vs historical runner execution results.; facet:surface=cli;
  facet:lifecycle=validation

---

---

## Scope

- Define CAS-friendly IR schemas (Pipeline + Logical Query).
- Implement `AuditEnvelope` in core.
- Refactor `di-effect-data` to support an IR-driven execution path.
- Implement a reference adapter for DuckDB or Polars.
- Add end-to-end parity tests for representative SQL pipelines.

---

## Success Criteria

- IR-first executes a golden SQL pipeline end-to-end.
- Parity harness confirms bit-for-bit result equality (or semantic equality where applicable).
- Policy gates pass with new IR-first audit evidence.

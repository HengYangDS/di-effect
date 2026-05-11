# Tasks: Adapter Enablement Stage of IR Execution Plan

---

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-04-13

---

## Completed Work

---

## Implementation

### Phase 1: Core Primitives (di-effect-core)

- [x] Define `PipelineIR` data models and CAS-friendly hashing logic.
- [x] Implement `AuditEnvelope` with mandatory governance fields.
- [x] Define `LogicalQueryIR` subset based on Substrait semantics.

### Phase 2: Adapter Contract (di-effect-orchestration)

- [x] Define the `EngineAdapter` abstract contract.
- [x] Implement IR-first dispatch logic in the runtime orchestrator.

### Phase 3: Data Extensions (di-effect-data)

- [x] Refactor `DataRunner` to consume `PipelineIR`.
- [x] Implement initial Substrait-to-DuckDB translation rules.
- [x] Add `ParityHarness` for regression testing.

### Phase 4: Validation & Parity

- [x] Run golden pipeline with IR-first runner.
- [x] Verify results via parity harness.
- [x] Final validation via policy gates.

---
Status: stable
Date: 2026-04-14
---

# Stage Plan (Month 1)

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)][ref-1]

## Stage Plan (Month 1)

| Stage ID                      | Scope                               | Exit Criteria                                |
| ----------------------------- | ----------------------------------- | -------------------------------------------- |
| `foundation_pipeline_ir`      | Pipeline IR + hash + CAS + envelope | Stable hashes and audit fields in all runs   |
| `foundation_query_ir_logical` | Substrait logical IR                | Logical IR artifacts generated for SQL steps |

Deliverables (`foundation_pipeline_ir`):

- Canonical Pipeline IR + hash per spec.
- CAS storage for IR artifacts.
- Audit envelope enforced in run payloads.

Deliverables (`foundation_query_ir_logical`):

- SQL to logical IR placeholder (`substrait.logical.placeholder`); full Substrait encoding deferred.
- Query IR hash + CAS artifacts.

### Stage `foundation_pipeline_ir` - Pipeline IR + Hash + CAS + Envelope

Deliverables:

- Canonical Pipeline IR payloads emitted from PipelineSpec.
- Deterministic hashing with stable ordering and `sha256:<digest>` format.
- CAS write + read helpers for pipeline IR artifacts.
- Audit envelope required fields enforced on compile and export paths.

Exit criteria:

- Identical PipelineSpec produces identical hashes across repeated runs.
- Compile and export payloads include required audit fields.
- CAS artifacts are written and referenced from pipeline plan/export payloads.

Evidence targets:

- `var/evidence/2026-02-26_ir_stage_foundation_pipeline_ir/` (pipeline IR + hash stability
  evidence).

Test gates:

- IR unit tests (pipeline canonicalization + hashing).
- Golden path compile/export smoke with IR artifacts attached.

Rollback plan:

- Revert to the prior release if IR emission blocks compilation or export.
- Preserve CAS artifacts for audit and replay even on rollback.

### Stage `foundation_query_ir_logical` - Substrait Logical IR Placeholder (SQL Steps)

Deliverables:

- Query IR logical payload for SQL steps with `substrait.logical.placeholder` format.
- Deterministic hashing and CAS storage for logical query IR.
- Audit envelope links to query IR logical hash.

Exit criteria:

- SQL steps emit query IR logical artifacts with stable hashes.
- Audit envelope includes `query.ir.logical.hash` when SQL steps exist.

Evidence targets:

- `var/evidence/2026-02-26_ir_stage_foundation_query_ir_logical/` (query IR logical artifacts).

Test gates:

- Query IR unit tests for SQL steps and hash stability.
- Pipeline compile/export smoke with SQL steps and query IR artifacts attached.

Rollback plan:

- Revert to the prior release if query IR emission blocks compilation or export.
- Preserve CAS artifacts for audit and replay even on rollback.

[ref-1]: ../../archive/ir-001-execution-plan.md

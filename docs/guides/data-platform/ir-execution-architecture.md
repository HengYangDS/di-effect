# Data Platform - IR Execution Architecture

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Executive Summary

This guide closes the IR planning and execution gap by documenting the canonical artifacts, emission
points, and migration phases for Pipeline IR + Query IR + audit envelope.

Key outcomes:

- Single semantic IR substrate with deterministic hashes.
- Audit envelope required for every emission.
- IR emission is always on in compile/export paths.
- Clear evolution path from IR emission to IR-first adapters without changing core runtime
  semantics.

______________________________________________________________________

## Scope and Non-Goals

Scope:

- Pipeline IR + Query IR artifacts and their canonicalization rules.
- Audit envelope fields and CAS layout.
- Emission points in compilation and orchestration export.
- Execution phases and status.

Non-goals:

- Full Substrait physical plan or optimizer in the first iteration.
- Forcing DolphinDB to execute Substrait directly.
- Changing core runtime semantics (Result/Effect/Computation/Injector).

______________________________________________________________________

## IR Artifact Model

### Pipeline IR (Schema v1)

Pipeline IR is produced from `PipelineSpec` and is the canonical pipeline semantic artifact.
Canonical fields:

- `schema_version`
- `name`
- `mode`
- `schedule`
- `owner`
- `tags`
- `metadata`
- `edges`
- `order`
- `steps`
- `run_context` (optional)

Evidence: [packages/di-effect-data/src/di_effect_data/ir/pipeline.py](../../../packages/di-effect-data/src/di_effect_data/ir/pipeline.py).

### Query IR (Schema v1)

Query IR is produced for SQL steps only and is logical-only in the initial phase. Canonical fields:

- `schema_version`
- `format` = `substrait.logical.placeholder`
- `steps`

SQL step payload fields:

- `step`
- `resource.uri` (optional)
- `resource.pack` (optional)
- `resource.cid` (optional)
- `sql.dialect` (optional)
- `sql.mode` (optional)
- `sql.params` (optional)
- `sql.text.hash` (optional)
- `sql.text` (optional)

Evidence: [packages/di-effect-data/src/di_effect_data/ir/query.py](../../../packages/di-effect-data/src/di_effect_data/ir/query.py).

### Audit Envelope

Required fields:

- `pipeline.ir.hash`
- `policy.profile`
- `policy.registry.version`

Optional fields:

- `release.version`
- `run_id`
- `query.ir.logical.hash`
- `query.ir.physical.hash`
- `engine.target`
- `engine.version`

Evidence: [packages/di-effect-data/src/di_effect_data/ir/envelope.py](../../../packages/di-effect-data/src/di_effect_data/ir/envelope.py).

______________________________________________________________________

## Canonicalization and Hashing

Canonicalization uses `safe_encode` and stable ordering for mappings, sequences, and sets. Payloads
are serialized with sorted keys and compact separators before hashing. Hashes use sha256 and follow
the `sha256:<digest>` format. The canonicalization logic is centralized in the shared IR helper and
used by both pipeline and query builders.

Evidence:

- [packages/di-effect-data/src/di_effect_data/ir/canonical.py](../../../packages/di-effect-data/src/di_effect_data/ir/canonical.py)
- [packages/di-effect-data/src/di_effect_data/ir/pipeline.py](../../../packages/di-effect-data/src/di_effect_data/ir/pipeline.py)
- [packages/di-effect-data/src/di_effect_data/ir/query.py](../../../packages/di-effect-data/src/di_effect_data/ir/query.py)
- [packages/di-effect-data/src/di_effect_data/ir/cas.py](../../../packages/di-effect-data/src/di_effect_data/ir/cas.py)
- [packages/di-effect-data/src/di_effect_data/script_registry.py](../../../packages/di-effect-data/src/di_effect_data/script_registry.py)

______________________________________________________________________

## CAS Layout and Environment

CAS stores IR artifacts under `var/artifacts/ir-cas` by default. Override with
`DI_EFFECT_IR_CAS_ROOT` when redirecting artifacts. CAS is content-addressable storage: artifacts
are stored by hash to guarantee immutability, dedup, and audit replay.

Layout:

- `pipeline-ir/<digest>.json`
- `query-ir-logical/<digest>.json`

Each file is newline-terminated JSON with deterministic key ordering.

Evidence: [packages/di-effect-data/src/di_effect_data/ir/cas.py](../../../packages/di-effect-data/src/di_effect_data/ir/cas.py).

______________________________________________________________________

## Emission and Attachment Points

Emission occurs in two primary paths.

- Pipeline compile path: `PipelineCompiler.compile_spec` emits IR and attaches artifacts to
  `PipelinePlan.ir`. Evidence:
  [packages/di-effect-data/src/di_effect_data/pipeline/plan.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan.py).
- Orchestration export path: `build_export_payload` emits IR and attaches artifacts to
  `payload['ir']` for adapter exports. Evidence:
  [packages/di-effect-orchestration/src/di_effect_orchestration/export.py](../../../packages/di-effect-orchestration/src/di_effect_orchestration/export.py).

______________________________________________________________________

## IR Emission and Failure Semantics

- IR emission is always on for compile and export paths.
- Failures raise `RuntimeError` and stop the run for compile/export callers.

Evidence: [packages/di-effect-data/src/di_effect_data/ir/runtime.py](../../../packages/di-effect-data/src/di_effect_data/ir/runtime.py).

______________________________________________________________________

## Substrait Strategy and DolphinDB Integration

Substrait adoption is logical-only in Phase 1. The format string remains
`substrait.logical.placeholder` and is used for audit, replay, and semantic parity, not direct
execution.

DolphinDB integration remains SQL-native; Substrait is not required to execute inside DolphinDB. The
IR layer provides a stable semantic contract that can be translated into engine-specific SQL or
physical plans in adapter space.

Evidence: ADR-037 and [packages/di-effect-data/src/di_effect_data/ir/query.py](../../../packages/di-effect-data/src/di_effect_data/ir/query.py).

______________________________________________________________________

## Gap Ledger (Phases)

| Phase | Scope                                       | Status      | Evidence / Notes                                                  |
| ----- | ------------------------------------------- | ----------- | ----------------------------------------------------------------- |
| 0     | Pipeline IR + CAS + envelope                | Implemented | `di_effect_data.ir` + compile/export emission (see Sections 3-6). |
| 1     | Substrait logical placeholder for SQL steps | Implemented | `format=substrait.logical.placeholder` in Query IR.               |
| 2     | IR-first engine adapter (DuckDB or Polars)  | Planned     | Contract defined below; adapter implementation pending.           |
| 3     | Governance hardening + consistency tests    | Planned     | Parity and audit tests defined below; enforcement pending.        |
| 4     | Rust canonicalizer + DataFusion adapter     | Planned     | Spec defined below; optional acceleration path.                   |
| 5     | Compute Unit Manifest migration             | Planned     | Migration plan defined below; execution pending.                  |
| 6     | Conformance + physical optimization         | Planned     | Physical plans + conformance suite; long-term target.             |

### Phase 2 - IR-First Engine Adapter (DuckDB or Polars)

Deliverables:

- Engine adapter contract that consumes Pipeline IR + Query IR.
- IR-first runner that consumes IR artifacts to drive engine execution.
- Logical-to-engine translation rules for SQL steps (Substrait placeholder to SQL).
- Parity harness that compares IR-driven results to baseline runner outputs.
- Performance budget and fallback policy for IR-driven runs.

Exit criteria:

- IR-first executes a representative SQL pipeline end-to-end with deterministic outputs.
- Parity checks pass for selected golden pipelines (hash + result equality).
- Clear rollback path to prior adapter versions without data loss.

Dependencies:

- Pipeline IR and Query IR artifacts (Phases 0-1).
- Adapter contract alignment in [Data Platform - Orchestration Adapters](adapters.md).

Evidence targets:

- `var/evidence/<run_id>/ir_phase2_adapter.log`
- `var/evidence/<run_id>/ir_phase2_parity.json`

### Phase 3 - Governance Hardening and Consistency Tests

Deliverables:

- Audit envelope validation gate (required fields enforced in policy checks).
- IR parity test suite (spec -> IR -> engine -> result) with regression thresholds.
- IR artifact lineage mapping to governance signals and run context.
- Policy registry alignment for IR-related keys and validation rules.

Exit criteria:

- Policy gates fail when audit envelope fields are missing or malformed.
- Parity suite reports green for baseline pipelines with evidence artifacts.
- Governance lineage references match IR hashes in audit reports.

Dependencies:

- IR-first adapter (Phase 2) for full parity coverage.
- Governance/observability contracts (ADR-027, data-platform governance guide).

Evidence targets:

- `var/evidence/<run_id>/ir_phase3_governance_checks.log`
- `var/evidence/<run_id>/ir_phase3_parity_matrix.json`

### Phase 4 - Rust Canonicalizer + DataFusion Adapter

Deliverables:

- Rust canonicalization library that produces identical hashes to Python.
- Stable Substrait encoding for the supported logical subset.
- DataFusion adapter that executes Substrait logical plans.
- Cross-language hash parity tests and FFI boundary spec.

Exit criteria:

- Python and Rust hashes match for the same Pipeline IR payloads.
- DataFusion runs a logical subset with deterministic outputs.
- FFI boundary is documented and stable for a release window.

Dependencies:

- Phase 2 IR-first semantics and Phase 3 parity tests.
- Substrait logical subset scope definition.

Evidence targets:

- `var/evidence/<run_id>/ir_phase4_hash_parity.json`
- `var/evidence/<run_id>/ir_phase4_datafusion.log`

### Phase 5 - Compute Unit Manifest Migration

Deliverables:

- Compute Unit Manifest schema and generator from Pipeline IR.
- Adapter exports updated to include manifest references.
- Migration tooling to backfill manifests for existing pipeline exports.
- Retirement policy for non-manifest orchestration payloads.

Exit criteria:

- Manifests are produced for all pipeline exports.
- Orchestrator exports reference manifest IDs without loss of metadata.
- No prior export path remains; manifests are mandatory.

Dependencies:

- Stable IR-first execution (Phase 2) and governance gates (Phase 3).

Evidence targets:

- `var/evidence/<run_id>/ir_phase5_manifest_migration.log`
- `var/evidence/<run_id>/ir_phase5_manifest_inventory.json`

### Phase 6 - Conformance and Physical Optimization (Ultimate)

Deliverables:

- Substrait physical plan encoding for the supported logical subset.
- Engine capability registry and conformance suite for multi-engine parity.
- Deterministic optimizer passes with explicit policy controls.
- Conformance reports and physical plan artifacts stored in CAS.

Exit criteria:

- Physical plan artifacts emitted with stable hashes and audit envelope fields.
- Conformance suite green for at least two engines (baseline + IR-first).
- Optimizer passes gated by policy with no regressions in parity tests.

Dependencies:

- Phase 2 IR-first adapter and Phase 3 governance gates.
- Substrait logical subset scope and capability registry keys.

Evidence targets:

- `var/evidence/<run_id>/ir_phase6_conformance.json`
- `var/evidence/<run_id>/ir_phase6_optimizer.log`
- `var/evidence/<run_id>/ir_phase6_physical_artifacts.log`

______________________________________________________________________

## Developer Workflow (Minimal)

- IR emission is always on; set `DI_EFFECT_IR_CAS_ROOT` to redirect CAS storage.
- Inspect artifacts under `var/artifacts/ir-cas/pipeline-ir` and
  `var/artifacts/ir-cas/query-ir-logical`.

### Runbooks

- [RUN-84](../reference/runbook-registry.md): Emit IR artifacts for data platform examples.
- [RUN-85](../reference/runbook-registry.md): Emit IR artifacts for the golden path run.
- [RUN-86](../reference/runbook-registry.md): IR unit tests.

### Runtime Validation (2026-02-28)

- Command:

  ```bash
  python -m scripts.run.run_tests \
    --pytest-args "tests/unit/di_effect_orchestration/test_export_contract.py" \
    --evidence-tag ir-cas-validation-20260228 \
    --no-cov-fail
  ```

- Test file: [tests/unit/di_effect_orchestration/test_export_contract.py](../../../tests/unit/di_effect_orchestration/test_export_contract.py).

- Result: export contract test passed; CAS artifacts present under `var/artifacts/ir-cas/`.

- Evidence: `var/evidence/ir-cas-validation-20260228/run-tests.log`

### Developer Experience, Coverage, and Cost

IR remains spec-first: authors work in `PipelineSpec` and metadata policy, while IR emission,
canonicalization, and CAS storage happen automatically in compile/export paths. Substrait is
logical-only until the IR-first adapter path is stable; DolphinDB stays SQL-native.

| Dimension       | Strengths                                                                 | Costs / Trade-offs                                                      |
| --------------- | ------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Developer UX    | No manual IR authoring; deterministic artifacts for debugging and replay. | Additional IR artifacts to inspect; stricter policy gates.              |
| Coverage        | All pipelines emit Pipeline IR; SQL steps emit Query IR.                  | Non-SQL steps need engine-specific adapters for parity validation.      |
| Flexibility     | Dual-path compatibility + adapter-level translation.                      | Adapter parity harness becomes a long-term maintenance requirement.     |
| Performance     | Optimizer and engine-specific plans are gated and optional.               | Physical plan support requires conformance tests and capability matrix. |
| Governance      | Audit envelope ties outputs to IR hashes.                                 | Governance gates can block runs until parity coverage is complete.      |
| Rust / FFI path | Optional Phase 4 acceleration with hash parity.                           | Cross-language maintenance and CI complexity.                           |

Cost-reduction levers (no loss of governance or determinism):

- Keep Python canonicalization as the default; enable Rust only after parity is proven.
- Constrain the Substrait logical subset and expand it only with parity evidence.
- Reuse policy registry validation across adapters to avoid per-engine re-implementation.

Smooth transition is enforced by dual-path compatibility: baseline runners remain supported while
IR-first adapters are gated by parity tests and audit envelope validation.

______________________________________________________________________

## References

- [ADR-037](../../adr/accepted/adr-037-ir-foundation-and-audit-envelope.md)
- [IR Execution Plan (Pipeline + Query IR + Audit
  Envelope)](../../planning/ir/ir-001-execution-plan.md)
- [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)

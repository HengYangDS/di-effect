---
Status: stable
Date: 2026-04-14
---

# Stage 0-1 Implementation Tasks and Footprint

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)][ref-1]

## Stage 0-1 Implementation Tasks (Completed)

Refactor:

- Add Pipeline IR schema, canonicalization, and hashing helpers under `di_effect_data.ir`.
- Add CAS helpers with deterministic JSON encoding and stable `sha256:<digest>` identifiers.
- Wire IR emission into `PipelineCompiler.compile_spec` and `build_export_payload`.
- Add audit envelope helpers and required field enforcement in compile/export paths.
- Add Query IR builder for SQL steps with `substrait.logical.placeholder` payloads.
- Link query IR hashes into the audit envelope when SQL steps exist.

Tests:

- Hash stability tests for Pipeline IR and Query IR.
- CAS write/read round-trip validation for pipeline/query artifacts.
- Envelope enforcement tests that fail on missing required fields.

Docs:

- IR execution architecture updates in `guides/data-platform/ir-execution-architecture.md`.
- Stage 0-1 plan summaries and evidence pointers in this plan.

Packaging:

- None (kept in existing extension packages; no new extras required).

Acceptance checklist:

- Pipeline IR + Query IR hashes deterministic across repeated runs.
- Audit envelope fields present on compile and export payloads.
- CAS artifacts written with stable paths and immutable content.

---

## Current Implementation Footprint

Stage 0-1 implementation evidence:

- Pipeline IR + CAS + envelope: `di_effect_data.ir` helpers and constants.
- IR emission wired into pipeline compilation (`PipelineCompiler.compile_spec`).
- IR emission wired into orchestration export (`build_export_payload`).
- Query IR placeholder for SQL steps (`substrait.logical.placeholder`).
- CAS env switch (`DI_EFFECT_IR_CAS_ROOT`); IR emission is always on in compile/export paths.

Primary evidence:

- [`packages/di-effect-data/src/di_effect_data/ir/`][ref-2]
- [`packages/di-effect-data/src/di_effect_data/pipeline/plan/`][ref-3]
- `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py`
  ([implementation][ref-4])

Known gaps (post Month 1):

- IR-first engine adapters (`adapter_enablement`).
- Governance parity checks and consistency tests (`governance_consistency`).
- Rust canonicalizer + DataFusion adapter (`cross_language_canonicalization`).
- Compute Unit Manifest migration (`manifest_migration`).
- Conformance suite + physical optimization (`conformance_optimization`).

See [`docs/guides/data-platform/ir-execution-architecture.md`][ref-5] for the detailed artifact
model and gap ledger.

[ref-1]: ../../archive/ir-001-execution-plan.md
[ref-2]: ../../../../packages/di-effect-data/src/di_effect_data/ir/
[ref-3]: ../../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/
[ref-4]: ../../../../packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py
[ref-5]: ../../../guides/data-platform/ir-execution-architecture.md

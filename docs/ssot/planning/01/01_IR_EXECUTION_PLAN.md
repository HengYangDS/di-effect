# 01.01 - IR Execution Plan (Pipeline + Query IR + Audit Envelope)

- **Document Series**: 01 Planning (Part 1/1)
- **Previous**: [../00/05_ECOSYSTEM_PLAN_APPENDIX.md](../00/05_ECOSYSTEM_PLAN_APPENDIX.md)
- **Next**: -
- **Reading Time**: 20 minutes
- **Last Updated**: 2026-03-01
- **Status**: Active
- **Status Notes**: ADR-037 accepted; P0-1 implemented; P2-6 detailed; effort ranges documented.
- **Version**: 0.5
- **Decision Date**: 2026-02-26
- **Scope**: IR foundation, Substrait logical IR, audit envelope, IR execution enforcement
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../README.md)

---

## 1. Executive Summary

This plan delivers a minimal, audit-grade IR foundation in under one month with mandatory IR
emission. It introduces Pipeline IR + Substrait logical IR, a mandatory audit envelope, and
CAS-backed artifacts, while keeping core runtime semantics unchanged as adapters adopt IR
consumption.

Key outcomes in the first month:

- Stable IR artifacts with deterministic hashing.
- Audit envelope enforced on all runs.
- Substrait logical IR generation for SQL steps.

---

## 2. Goals

- Establish Pipeline IR as the canonical semantic artifact.
- Introduce Substrait logical IR for relational steps.
- Use CAS (content-addressable storage) for immutable IR artifacts and audit replay.
- Enforce audit envelope fields across execution paths.
- Enforce IR emission across compile and export paths.

CAS stores IR payloads by their hash to guarantee immutable, deduplicated artifacts and stable audit
replay.

---

## 3. Non-goals

- Replacing core runtime semantics (Result/Effect/Computation/Injector).
- Delivering full physical-plan optimization.
- Forcing DolphinDB to execute Substrait directly.

---

## 4. Dependencies

- ADR-037 (IR foundation and audit envelope).
- ADR-034 (Pipeline DSL contract).
- ADR-035 (Adapter parity rules).
- Policy registry SSOT (`di_effect_data/policy/registry.toml`).

---

## 5. Phase Plan (Month 1)

| Phase | Scope                               | Exit Criteria                                |
| ----- | ----------------------------------- | -------------------------------------------- |
| 0     | Pipeline IR + hash + CAS + envelope | Stable hashes and audit fields in all runs   |
| 1     | Substrait logical IR                | Logical IR artifacts generated for SQL steps |

Deliverables (Phase 0):

- Canonical Pipeline IR + hash per spec.
- CAS storage for IR artifacts.
- Audit envelope enforced in run payloads.

Deliverables (Phase 1):

- SQL to logical IR placeholder (`substrait.logical.placeholder`); full Substrait encoding deferred.
- Query IR hash + CAS artifacts.

### 5.1 Phase 0 - Pipeline IR + Hash + CAS + Envelope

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

- `var/evidence/2026-02-26_ir_phase0/` (pipeline IR + hash stability evidence).

Test gates:

- IR unit tests (pipeline canonicalization + hashing).
- Golden path compile/export smoke with IR artifacts attached.

Rollback plan:

- Revert to the prior release if IR emission blocks compilation or export.
- Preserve CAS artifacts for audit and replay even on rollback.

### 5.2 Phase 1 - Substrait Logical IR Placeholder (SQL Steps)

Deliverables:

- Query IR logical payload for SQL steps with `substrait.logical.placeholder` format.
- Deterministic hashing and CAS storage for logical query IR.
- Audit envelope links to query IR logical hash.

Exit criteria:

- SQL steps emit query IR logical artifacts with stable hashes.
- Audit envelope includes `query.ir.logical.hash` when SQL steps exist.

Evidence targets:

- `var/evidence/2026-02-26_ir_phase1/` (query IR logical artifacts).

Test gates:

- Query IR unit tests for SQL steps and hash stability.
- Pipeline compile/export smoke with SQL steps and query IR artifacts attached.

Rollback plan:

- Revert to the prior release if query IR emission blocks compilation or export.
- Preserve CAS artifacts for audit and replay even on rollback.

---

## 6. Current Implementation Footprint

Phase 0-1 implementation evidence:

- Pipeline IR + CAS + envelope: `di_effect_data.ir` helpers and constants.
- IR emission wired into pipeline compilation (`PipelineCompiler.compile_spec`).
- IR emission wired into orchestration export (`build_export_payload`).
- Query IR placeholder for SQL steps (`substrait.logical.placeholder`).
- CAS env switch (`DI_EFFECT_IR_CAS_ROOT`); IR emission is always on in compile/export paths.

Primary evidence:

- `packages/di-effect-data/src/di_effect_data/ir/`
- `packages/di-effect-data/src/di_effect_data/pipeline/plan.py`
- `packages/di-effect-orchestration/src/di_effect_orchestration/export.py`

Known gaps (post Month 1):

- IR-first engine adapters (Phase 2).
- Governance parity checks and consistency tests (Phase 3).
- Rust canonicalizer + DataFusion adapter (Phase 4).
- Compute Unit Manifest migration (Phase 5).
- Conformance suite + physical optimization (Phase 6).

See `docs/ssot/guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md` for the detailed artifact model
and gap ledger.

---

## 7. Cross-Agent Coordination

Evidence locations:

- `var/evidence/2026-02-26_ir_phase0/` (pipeline IR + hashes)
- `var/evidence/2026-02-26_ir_phase1/` (Substrait logical IR artifacts)

Pause and resume rules:

- Pause if audit envelope fields are missing in any run.
- Resume when envelope checks pass and hashes are stable across runs.

Rollback rules:

- Roll back to the prior release if IR emission causes regressions.
- Preserve CAS artifacts for audit even on rollback.

---

## 8. Phase 2-6 Detailed Plan (Post Month 1)

### 8.1 Phase 2 - IR-First Engine Adapter (DuckDB or Polars)

Deliverables:

- Engine adapter contract that consumes Pipeline IR + Query IR.
- IR-first runner that consumes IR artifacts to drive engine execution.
- Logical-to-engine translation rules for SQL steps.
- Parity harness comparing IR-driven results to baseline runner outputs.
- Performance budget and rollback policy.

Exit criteria:

- IR-first executes a representative SQL pipeline end-to-end.
- Parity checks pass for golden pipelines (hash + result equality).
- Prior adapter versions remain available as rollback paths.

Evidence targets:

- `var/evidence/<run_id>/ir_phase2_adapter.log`
- `var/evidence/<run_id>/ir_phase2_parity.json`

Contracts and artifacts:

- Adapter contract entry in `docs/ssot/guides/data-platform/03_ADAPTERS.md`.
- Engine selection metadata keys in `di_effect_data/policy/registry.toml`.
- IR execution trace fields wired into audit envelope payloads.

Test gates:

- IR unit tests: `tests/unit/di_effect_data/test_ir.py`.
- Golden path run for a representative SQL pipeline with IR artifacts attached.

Rollback plan:

- Roll back to the prior adapter version and re-run parity checks.

### 8.2 Phase 3 - Governance Hardening and Consistency Tests

Deliverables:

- Audit envelope validation gate enforced by policy checks.
- IR parity test suite with regression thresholds.
- Lineage mapping from IR hashes to governance artifacts.
- Policy registry alignment for IR-related keys.

Exit criteria:

- Policy gates fail on missing audit envelope fields.
- Parity suite green for baseline pipelines with evidence artifacts.
- Governance lineage references match IR hashes in audit reports.

Evidence targets:

- `var/evidence/<run_id>/ir_phase3_governance_checks.log`
- `var/evidence/<run_id>/ir_phase3_parity_matrix.json`

Contracts and artifacts:

- Policy registry entries for audit envelope keys and IR lineage fields.
- Governance guide updates for IR lineage and audit requirements.

Test gates:

- Policy gate must fail on missing audit envelope fields.
- Parity suite must report zero regressions on baseline pipelines.

Rollback plan:

- Roll back to the prior adapter version and disable enforcement gates until coverage is restored.

### 8.3 Phase 4 - Rust Canonicalizer + DataFusion Adapter

Deliverables:

- Rust canonicalization library with hash parity to Python.
- Substrait encoding for the supported logical subset.
- DataFusion adapter executing logical plans.
- FFI boundary spec and integration tests.

Exit criteria:

- Python and Rust hashes match for the same IR payloads.
- DataFusion executes a logical subset with deterministic outputs.
- FFI boundary documented and stable for a release window.

Evidence targets:

- `var/evidence/<run_id>/ir_phase4_hash_parity.json`
- `var/evidence/<run_id>/ir_phase4_datafusion.log`

Contracts and artifacts:

- Rust crate API for canonicalization and hashing.
- FFI boundary spec for Python \<-> Rust integration.

Test gates:

- Cross-language hash parity tests for canonical payloads.
- DataFusion execution smoke on the logical subset.

Rollback plan:

- Default to Python canonicalizer; keep Rust optional until parity is stable.

### 8.4 Phase 5 - Compute Unit Manifest Migration

Deliverables:

- Compute Unit Manifest schema and generator from Pipeline IR.
- Adapter exports updated to include manifest references.
- Migration tooling to backfill manifests for existing pipeline exports.
- Retirement policy for non-manifest orchestration payloads.

Exit criteria:

- Manifests produced for all pipeline exports.
- Orchestrator exports reference manifest IDs without metadata loss.
- No prior export path remains; manifests are mandatory.

Evidence targets:

- `var/evidence/<run_id>/ir_phase5_manifest_migration.log`
- `var/evidence/<run_id>/ir_phase5_manifest_inventory.json`

Contracts and artifacts:

- Manifest schema and ID mapping rules.
- Adapter export extensions to reference manifests.

Test gates:

- Manifest inventory validation (no missing pipeline references).
- Adapter export validation with manifest references.

Rollback plan:

- Keep prior adapter exports operational with a documented sunset window.

### 8.5 Phase 6 - Conformance and Physical Optimization (Ultimate)

Deliverables:

- Substrait physical plan encoding for the supported logical subset.
- Engine capability registry and conformance suite for multi-engine parity.
- Deterministic optimization passes with explicit policy controls.
- Conformance reports and physical plan artifacts stored in CAS.

Exit criteria:

- Physical plan artifacts emitted with stable hashes and audit envelope fields.
- Conformance suite green for at least two engines (baseline + IR-first).
- Optimizer passes gated by policy with no regressions in parity tests.

Evidence targets:

- `var/evidence/<run_id>/ir_phase6_conformance.json`
- `var/evidence/<run_id>/ir_phase6_optimizer.log`
- `var/evidence/<run_id>/ir_phase6_physical_artifacts.log`

Contracts and artifacts:

- Capability registry keys in `di_effect_data/policy/registry.toml`.
- Substrait physical subset spec and engine capability matrix.
- Optimizer policy documentation and rollback guardrails.

Test gates:

- Conformance suite and parity regression matrix.
- Optimizer on/off comparison with baseline outputs.

Rollback plan:

- Disable optimizer passes and fall back to logical plans only.
- Preserve CAS artifacts for audit and replay.

### 8.6 Cross-Phase Guardrails

- Core runtime semantics remain unchanged.
- Optional dependencies stay in extension packages or extras.
- Deterministic hashing must match across all emitters.
- Audit envelope is required when IR is emitted.
- Dual-path compatibility means prior runners and IR-first adapters execute in parallel with parity
  checks, and the prior path remains a supported rollback until governance gates pass.

### 8.7 Phase Workstream Sequencing (Refactor -> Tests -> Docs -> Packaging)

SSOT or ADR updates still land before refactors when contracts or public APIs change. Within each
phase execution cycle, the order of work is refactor -> tests -> docs -> packaging so that parity
and governance gates remain the primary stop condition.

| Phase | Refactor Focus                                                                                                                             | Tests                                                         | Docs                                                             | Packaging                                   |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------- | ---------------------------------------------------------------- | ------------------------------------------- |
| 2     | IR-first runner in `di_effect_data`; adapter contract in `di_effect_orchestration`; engine bindings in `di_effect_dataeng`/`di_effect_db`. | Parity harness + golden pipeline regression + hash stability. | Adapter contract + IR architecture phase status + runbook notes. | No new extras until parity gates are green. |
| 3     | Policy gate enforcement + lineage mapping in `di_effect_data/policy`.                                                                      | Audit envelope gate + parity regression matrix.               | Governance/compliance guides + policy registry updates.          | Sync policy registry artifacts.             |
| 4     | Optional Rust canonicalizer + FFI boundary + DataFusion adapter.                                                                           | Cross-language hash parity + DataFusion smoke.                | FFI boundary spec + engine capability notes.                     | Optional Rust extra if adopted.             |
| 5     | Compute Unit Manifest schema + export migration.                                                                                           | Manifest inventory validation + export checks.                | Manifest spec + migration runbook.                               | Manifest version in export payload.         |
| 6     | Conformance suite + optimizer passes + capability registry.                                                                                | Conformance matrix + optimizer on/off parity.                 | Capability matrix + optimizer policy.                            | Engine extras after parity stability.       |

### 8.8 Data Platform Scenario Mapping (MySQL -> DolphinDB -> Service)

The SQL-first extraction and loading flow remains the canonical path for MySQL to DolphinDB. IR
emission attaches to compile/export, and Query IR covers the SQL steps that map into DolphinDB SQL
during adapter translation. Unified service layers consume DolphinDB outputs while audit envelopes
tie results to IR hashes for governance.

References:

- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING.md`
- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/03_DOLPHINDB_IN_DATABASE_TRANSFORM.md`
- `docs/ssot/guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md`

---

## 9. Effort, Timeline, and Resourcing (Post Month 1)

Assumptions:

- Phase 0-1 already implemented in the current codebase.
- Phase 2 starts with one engine target (DuckDB or Polars), not both.
- Phase 4 Rust/DataFusion work is optional and can be staged after Phase 3.

Estimated effort ranges (one iteration, excluding reruns from parity regressions):

| Phase | Target Duration | Team Size | Notes                                              |
| ----- | --------------- | --------- | -------------------------------------------------- |
| 2     | 2-4 weeks       | 1-2 eng   | Adapter contract, IR-first runner, parity harness. |
| 3     | 2-3 weeks       | 1-2 eng   | Governance gates, parity matrix, lineage mapping.  |
| 4     | 4-8 weeks       | 2-3 eng   | Rust canonicalizer, FFI, DataFusion adapter.       |
| 5     | 2-4 weeks       | 1-2 eng   | Manifest schema + migration tooling.               |
| 6     | 6-12 weeks      | 2-4 eng   | Conformance suite + physical optimization passes.  |

Critical path (Phase 2 -> 6) typically spans 4-7 months with 2-3 engineers, assuming no engine swap
midstream and parity regressions are contained.

Primary cost drivers:

- Parity and governance test coverage expansion.
- Cross-language canonicalization and FFI hardening (Phase 4).
- Conformance suite and optimizer regression checks (Phase 6).

---

## 10. Risk Register (Plan-Specific)

| Risk                                          | Impact                               | Mitigation                                                  |
| --------------------------------------------- | ------------------------------------ | ----------------------------------------------------------- |
| Parity drift between prior and IR-first paths | Incorrect outputs and loss of trust  | Enforce parity harness before enabling IR-first by default. |
| Engine-specific semantics leak into IR        | Hard-to-port IR and governance drift | Keep IR logical; translate at adapter boundary only.        |
| Substrait subset expansion without tests      | Regression and audit gaps            | Gate subset changes behind parity and audit tests.          |
| FFI boundary instability (Phase 4)            | Integration churn                    | Keep Rust optional until hash parity is stable.             |
| Governance enforcement too early              | Blocked pipelines                    | Stage enforcement after Phase 3 parity coverage.            |

---

## 11. Open Decisions

- Final engine target for Phase 2 (DuckDB or Polars) based on workload fit.
- Substrait logical subset definition for full encoding (Phase 4/6).
- Governance lineage system of record for audit linkage.

---

## 12. References

- [ADR-037](../../adr/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md)
- [../../guides/data-platform/13_SPEC_PLAN_RUNNER.md](../../guides/data-platform/13_SPEC_PLAN_RUNNER.md)
- [../../guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md](../../guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md)

---
Status: stable
Date: 2026-04-14
---

# Stage 2-6 Detailed Plan

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)][ref-1]

## Stage 2-6 Detailed Plan (Post Month 1)

### Stage `adapter_enablement` - IR-First Engine Adapter (DuckDB or Polars)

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

- `var/evidence/<run_id>/ir_stage_adapter_enablement.log`
- `var/evidence/<run_id>/ir_stage_adapter_enablement_parity.json`

Contracts and artifacts:

- Adapter contract entry in
  [`docs/guides/data-platform/adapters.md`](../../../guides/data-platform/adapters.md).
- Engine selection metadata keys in
  [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][ref-2].
- IR execution trace fields wired into audit envelope payloads.

Test gates:

- IR unit tests: [`tests/unit/di_effect_data/ir/execution/test_ir_runner.py`][ref-3].
- Golden path run for a representative SQL pipeline with IR artifacts attached.

Rollback plan:

- Roll back to the prior adapter version and re-run parity checks.

### Stage `governance_consistency` - Governance Hardening and Consistency Tests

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

- `var/evidence/<run_id>/ir_stage_governance_consistency_checks.log`
- `var/evidence/<run_id>/ir_stage_governance_consistency_parity_matrix.json`

Contracts and artifacts:

- Policy registry entries for audit envelope keys and IR lineage fields.
- Governance guide updates for IR lineage and audit requirements.

Test gates:

- Policy gate must fail on missing audit envelope fields.
- Parity suite must report zero regressions on baseline pipelines.

Rollback plan:

- Roll back to the prior adapter version and disable enforcement gates until coverage is restored.

### Stage `cross_language_canonicalization` - Rust Canonicalizer + DataFusion Adapter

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

- `var/evidence/<run_id>/ir_stage_cross_language_canonicalization_hash_parity.json`
- `var/evidence/<run_id>/ir_stage_cross_language_canonicalization_datafusion.log`

Contracts and artifacts:

- Rust crate API for canonicalization and hashing.
- FFI boundary spec for Python \<-> Rust integration.

Test gates:

- Cross-language hash parity tests for canonical payloads.
- DataFusion execution smoke on the logical subset.

Rollback plan:

- Default to Python canonicalizer; keep Rust optional until parity is stable.

### Stage `manifest_migration` - Compute Unit Manifest Migration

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

- `var/evidence/<run_id>/ir_stage_manifest_migration.log`
- `var/evidence/<run_id>/ir_stage_manifest_inventory.json`

Contracts and artifacts:

- Manifest schema and ID mapping rules.
- Adapter export extensions to reference manifests.

Test gates:

- Manifest inventory validation (no missing pipeline references).
- Adapter export validation with manifest references.

Rollback plan:

- Keep prior adapter exports operational with a documented sunset window.

### Stage `conformance_optimization` - Conformance and Physical Optimization (Ultimate)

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

- `var/evidence/<run_id>/ir_stage_conformance_optimization.json`
- `var/evidence/<run_id>/ir_stage_conformance_optimization_optimizer.log`
- `var/evidence/<run_id>/ir_stage_conformance_optimization_physical_artifacts.log`

Contracts and artifacts:

- Capability registry keys in
  [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][ref-4].
- Substrait physical subset spec and engine capability matrix.
- Optimizer policy documentation and rollback guardrails.

Test gates:

- Conformance suite and parity regression matrix.
- Optimizer on/off comparison with baseline outputs.

Rollback plan:

- Disable optimizer passes and fall back to logical plans only.
- Preserve CAS artifacts for audit and replay.

[ref-1]: ../../archive/ir-001-execution-plan.md
[ref-2]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-3]: ../../../../tests/unit/di_effect_data/ir/execution/test_ir_runner.py
[ref-4]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml

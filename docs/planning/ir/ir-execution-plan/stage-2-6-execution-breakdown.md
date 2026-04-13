# Stage 2-6 Execution Breakdown

- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](../ir-001-execution-plan.md)

## Stage 2-6 Execution Breakdown (Refactor -> Tests -> Docs -> Packaging)

Stage `adapter_enablement` (IR-first adapter):

- Refactor: define IR-first runner interface, engine selection metadata, logical-to-engine SQL
  translation, and execution trace attachments.
- Tests: parity harness with golden pipelines, hash stability regression, performance budget smoke.
- Docs: adapter contract update, IR execution architecture status, runbook notes for engine toggle.
- Packaging: keep existing extras only; add new engine extra only if parity gates are green.
- Acceptance: parity green, rollback path documented, audit envelope includes engine metadata.

Stage `governance_consistency` (governance hardening):

- Refactor: policy gate enforcement for audit envelope, lineage mapping from IR hashes, registry
  key alignment.
- Tests: negative tests for missing envelope fields, parity matrix regression suite.
- Docs: governance/compliance guides updated with IR lineage and audit envelope rules.
- Packaging: sync policy registry artifacts after changes.
- Acceptance: policy gates fail on missing envelope fields; parity suite shows zero regressions.

Stage `cross_language_canonicalization` (Rust canonicalizer + DataFusion):

- Refactor: Rust canonicalizer crate, FFI boundary, Substrait logical encoding subset, DataFusion
  adapter.
- Tests: cross-language hash parity, DataFusion logical subset smoke, FFI boundary tests.
- Docs: FFI boundary spec and engine capability notes.
- Packaging: optional Rust extra group, kept off by default until parity is stable.
- Acceptance: hash parity holds across Python/Rust, DataFusion smoke is deterministic.

Stage `manifest_migration` (Compute Unit Manifest migration):

- Refactor: manifest schema, generator from Pipeline IR, export payload migration tooling.
- Tests: manifest inventory validation, export payload regression checks.
- Docs: manifest spec and migration runbook.
- Packaging: export payload version bump with backward-compatibility window.
- Acceptance: all exports reference manifests; legacy paths sunset with rollback window intact.

Stage `conformance_optimization` (conformance + physical optimization):

- Refactor: physical plan encoding subset, capability registry, deterministic optimizer passes.
- Tests: conformance suite across engines, optimizer on/off parity matrix.
- Docs: capability matrix, optimizer policy and rollback guardrails.
- Packaging: enable engine extras only after conformance gates are stable.
- Acceptance: physical artifacts emitted with stable hashes and audit envelope fields; optimizer
  passes gated by policy without parity regressions.

______________________________________________________________________

## Cross-Stage Guardrails

- Core runtime semantics remain unchanged.
- Optional dependencies stay in extension packages or extras.
- Deterministic hashing must match across all emitters.
- Audit envelope is required when IR is emitted.
- Dual-path compatibility means prior runners and IR-first adapters execute in parallel with parity
  checks, and the prior path remains a supported rollback until governance gates pass.

______________________________________________________________________

## Stage Workstream Sequencing (Refactor -> Tests -> Docs -> Packaging)

SSOT or ADR updates still land before refactors when contracts or public APIs change. Within each
stage execution cycle, the order of work is refactor -> tests -> docs -> packaging so that parity
and governance gates remain the primary stop condition.

| Stage                             | Refactor Focus                                                                                                                             | Tests                                                         | Docs                                                             | Packaging                                   |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------- | ---------------------------------------------------------------- | ------------------------------------------- |
| `adapter_enablement`              | IR-first runner in `di_effect_data`; adapter contract in `di_effect_orchestration`; engine bindings in `di_effect_dataeng`/`di_effect_db`. | Parity harness + golden pipeline regression + hash stability. | Adapter contract + IR architecture stage status + runbook notes. | No new extras until parity gates are green. |
| `governance_consistency`          | Policy gate enforcement + lineage mapping in `di_effect_data/policy`.                                                                      | Audit envelope gate + parity regression matrix.               | Governance/compliance guides + policy registry updates.          | Sync policy registry artifacts.             |
| `cross_language_canonicalization` | Optional Rust canonicalizer + FFI boundary + DataFusion adapter.                                                                           | Cross-language hash parity + DataFusion smoke.                | FFI boundary spec + engine capability notes.                     | Optional Rust extra if adopted.             |
| `manifest_migration`              | Compute Unit Manifest schema + export migration.                                                                                           | Manifest inventory validation + export checks.                | Manifest spec + migration runbook.                               | Manifest version in export payload.         |
| `conformance_optimization`        | Conformance suite + optimizer passes + capability registry.                                                                                | Conformance matrix + optimizer on/off parity.                 | Capability matrix + optimizer policy.                            | Engine extras after parity stability.       |

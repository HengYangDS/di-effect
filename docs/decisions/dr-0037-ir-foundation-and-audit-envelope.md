---
subject: di-effect:decision:dr-0037
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-data/src/di_effect_data/ir/execution/emit.py
    - ../../packages/di-effect-data/src/di_effect_data/ir/translation/envelope.py
decision_id: DR-0037
decision_status: accepted
owner: architecture-committee
date: 2026-02-26
decision_changed: 2026-02-27
record_reviewed: 2026-11-15
---

# DR-0037: Unified IR Foundation and Audit Envelope

## Context

The data platform runs on a deterministic spec, plan and runner substrate for pipeline execution
and adapter parity. As integrations spread across Python and Rust engines, consistent semantics and
auditability require one IR truth independent of any execution backend.

Governance requirements in quantitative platforms demand immutable, traceable execution evidence
and a strict separation between business logic and policy enforcement. A unified IR substrate with a
mandatory audit envelope meets those requirements without changing core runtime semantics.

The question is what the minimal, deterministic IR substrate is that enables cross-engine execution
and audit-grade governance. Three invariants bound the answer:

- Semantic invariant: the IR is the single source of truth for pipeline and query semantics.
- Determinism invariant: canonical encoding and hashing are stable for identical input.
- Governance invariant: every execution carries an audit envelope with required fields.

The substrate has to provide four artifacts:

- Pipeline IR: a canonical representation of pipeline structure and metadata.
- Query IR: Substrait logical plans for relational steps.
- An audit envelope with the fields that traceability and policy enforcement require.
- Content-addressable storage, hash-addressed, for the IR and audit payloads.

It rests on three assumptions:

- The initial implementation is Python-first, and Rust is optional acceleration for the future.
- Substrait coverage starts with a minimal logical subset and expands over time.
- Core runtime semantics stay unchanged
  ([DR-0002](dr-0002-effect-five-layer.md), [DR-0023](dr-0023-result-type-definition.md),
  [DR-0028](dr-0028-error-channel-policy.md)).

Three non-goals follow: no vendor runtime or orchestration engine is embedded in the core, DolphinDB
is not replaced and is not forced to execute Substrait directly, and the first iteration needs no
full physical-plan optimizer.

Other owners set the constraints, and this record refers to them without restating them:

- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-data/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Core boundary: the semantics of `Result`, `Effect`, `Computation` and `Injector` do not change.
- Optional dependencies: a heavy dependency must stay in an extension or an extra.
- Metadata keys: the
  [policy registry](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)
  and the [data platform appendix](../guides/data-platform/appendix.md) own them.
- Documentation: a new single-source-of-truth document must be registered in the document
  registry.
- The record sets no performance budget of its own; the
  [benchmark guide](../guides/perf/benchmarks.md) holds the targets that apply.

## Decision

The extension introduces a unified IR foundation, a Pipeline IR and a Substrait logical Query IR,
with a mandatory audit envelope, stored in content-addressable storage, and enforced as the single
execution path.

Each invariant has one guarantee:

| Invariant             | How the design guarantees it                             |
| --------------------- | -------------------------------------------------------- |
| Semantic invariant    | Pipeline IR and Query IR are the sole semantic artifacts |
| Determinism invariant | Canonical encoding and stable hashing                    |
| Governance invariant  | Every execution carries an audit envelope                |

Each component maps to one data structure:

| Component      | Data structure                          | Reason                            |
| -------------- | --------------------------------------- | --------------------------------- |
| Pipeline IR    | canonical JSON with a schema            | Deterministic pipeline semantics  |
| Query IR       | a Substrait logical plan                | Cross-engine relational semantics |
| Audit envelope | a structured payload with required keys | Governance and traceability       |
| CAS artifact   | hash-addressed JSON or bytes            | Immutable evidence                |
| IR enforcement | always-on IR emission                   | Remove the migration switches     |

Two rules follow:

- The core runtime stays unchanged, and all IR work is extension-level.
- Query IR is logical-only in the initial phase, and a physical plan belongs to the engine.

IR emission is mandatory and attached to every pipeline execution and export. There is no IR mode
switch, and a failure in IR emission is treated as an error.

The unified IR with its audit envelope won over the alternatives on a single semantic truth,
cross-engine portability and audit-grade traceability. It costs new tooling and new adapter paths,
and it needs a staged migration.

## Alternatives Rejected

The record weighed three options and adopted none:

| Option                    | Assessment                                   | Conclusion  |
| ------------------------- | -------------------------------------------- | ----------- |
| Orchestrator-native specs | Fast per engine, high drift                  | Not adopted |
| Custom query IR           | High control, low ecosystem interoperability | Not adopted |
| Physical IR first         | High complexity, premature optimization      | Not adopted |

The record's comparison adds a reason for two of them:

- Orchestrator-native DSLs integrate quickly for one orchestrator but drift semantically, govern
  inconsistently and guarantee no cross-engine parity.
- A custom query IR is tailored to the domain but costs high maintenance and offers low ecosystem
  interoperability.

For physical IR first the record gives no reason beyond the assessment in the table.

## Consequences and Boundary

The decision has three advantages:

- Unified semantics: the IR is the only source of truth across adapters and engines.
- Auditability: a hash-addressed artifact gives a deterministic trace and replay.
- Enforcement: IR emission is mandatory, which reduces drift during execution.

It carries three risks:

| Risk                    | Impact            | Level  | Mitigation                           |
| ----------------------- | ----------------- | ------ | ------------------------------------ |
| Adapter complexity      | Increased effort  | Medium | Stage IR rollout, limit scope        |
| Substrait coverage gaps | Partial execution | Medium | Use compute units for gaps           |
| Governance overhead     | Slower onboarding | Medium | Tooling and defaults for base policy |

The record estimates cost and scope:

- Development cost: a medium to high initial investment, with less drift over the long term.
- Maintenance cost: medium, driven by adapter updates and schema evolution.
- Impact scope: [di-effect-data](../../packages/di-effect-data/README.md),
  [di-effect-governance](../../packages/di-effect-governance/README.md) and the adapters.

The boundary of the record:

- It introduces an extension-level IR substrate and audit envelope. The record gave its scope as
  the extension package [di-effect-data](../../packages/di-effect-data/README.md), IR and
  governance; that package holds no module named governance.
- `Result`, `Effect`, `Computation` and `Injector` keep their semantics.
- No vendor runtime or orchestration engine enters the core, DolphinDB is not replaced and is not
  forced to execute Substrait directly, and no full physical-plan optimizer is required in the
  first iteration.
- A reader starts from the invariants, then the constraints, then the design, keeps the governance
  and audit fields explicit, and embeds no vendor runtime in the core.

## Evidence and Revisit

The kept code owns these facts:

- The emission:
  [`ir/execution/emit.py`](../../packages/di-effect-data/src/di_effect_data/ir/execution/emit.py).
- The emitted envelope:
  [`ir/translation/envelope.py`](../../packages/di-effect-data/src/di_effect_data/ir/translation/envelope.py).
- The two pipeline IR builders:
  [`ir/translation/pipeline.py`](../../packages/di-effect-data/src/di_effect_data/ir/translation/pipeline.py)
  and
  [`ir/translation/builder.py`](../../packages/di-effect-data/src/di_effect_data/ir/translation/builder.py).
- The local content-addressable storage:
  [`ir/storage/cas.py`](../../packages/di-effect-data/src/di_effect_data/ir/storage/cas.py).
- The typed IR and the typed envelope, in the core:
  [`ir/base.py`](../../packages/di-effect-core/src/di_effect_core/ir/base.py) and
  [`ir/audit.py`](../../packages/di-effect-core/src/di_effect_core/ir/audit.py).
- The two runners:
  [`pipeline/plan/runner.py`](../../packages/di-effect-data/src/di_effect_data/pipeline/plan/runner.py)
  and
  [`ir/execution/runner.py`](../../packages/di-effect-data/src/di_effect_data/ir/execution/runner.py).
- The IR artifact model and the CAS layout as a guide:
  [`ir-execution-architecture.md`](../guides/data-platform/ir-execution-architecture.md) and
  [`spec-plan-runner.md`](../guides/data-platform/spec-plan-runner.md).

Checked on 2026-11-15, these parts of the decision hold in the code:

- `emit_pipeline_ir` builds the pipeline IR mapping and writes it to content-addressable storage.
  When a step has the resource type `sql` it builds the logical Query IR and writes that too. It
  then builds the envelope from the hashes and returns the payload, the storage record, the query
  part and the envelope.
- The plan compiler in `pipeline/plan/compiler.py` and the orchestration compile step in
  `runtime/compilation.py` call `emit_pipeline_ir` on every compile, and each wraps any exception
  in `RuntimeError("IR emission failed")`. A search under `packages/` for `ir_mode`,
  `ir_enabled`, `enable_ir` or a dual-path name prints no match; the same search finds
  `emit_pipeline_ir` in three files.
- `write_cas_json` serializes the mapping as JSON with sorted keys, hashes that text with
  `compute_hash_text` and names the file by the digest. A probe emitted one spec twice and got the
  same stored hash both times.

Checked on the same day, the code differs from the decision in six ways. None is repaired here.

- The IR is not the execution path. `PipelineRunner.run_plan` runs `plan.computations`, which the
  compiler builds from the step callables of the spec, and it never reads `plan.ir`. A probe
  replaced `plan.ir` with a mapping that is no IR and the run returned the same results. The
  compiler stores the emitted artifacts on the plan, the orchestration plan copies them into its
  payload, and two governance helpers accept an IR mapping as an argument. `IRRunner`, the IR-first
  runner, hands a `PipelineIR` to an engine adapter, and a search under `packages/` finds no use of
  it outside its own module.
- One spec yields two pipeline IR forms with two hashes. `translate_spec_to_ir` returns the typed
  `PipelineIR` of the core, with the fields `name`, `version`, `steps` and `metadata`.
  `build_pipeline_ir` returns a mapping with eleven keys, among them `edges`, `order`, `roots` and
  `schema_version`. Emission stores the mapping. `PipelineIR.compute_cas_hash` hashes the typed
  object, and only `IRRunner.run` calls it. The probe got two different digests for the same spec,
  so the stored hash is not the hash of `compute_cas_hash`. Each form is stable on its own, and the
  semantic invariant of one IR truth does not hold.
- Two different objects are called the audit envelope. `AuditEnvelope` in the core is an
  `attrs.frozen` class with `cas_hash`, `governance_stage`, `origin`, `timestamp` and `metadata`.
  `IRRunner.run` builds one and discards it, and the probe's result carried no envelope. What
  emission attaches is a plain mapping from `build_ir_envelope`. Its required keys are
  `pipeline.ir.hash`, `policy.profile` and `policy.registry.version`; it adds the query hashes, the
  engine target and version, `release.version` and `run_id` when they are present; and it has none
  of the fields of `AuditEnvelope`. Its `extra` argument is applied last: the probe passed
  `pipeline.ir.hash` in `extra` and the emitted envelope carried the passed value.
- Query IR is a placeholder. `build_query_logical_ir` records `substrait.logical.placeholder` as
  the format with schema version 1 and does not build a Substrait plan.
- The IR work is not all extension-level. `AuditEnvelope` and the `PipelineIR` types live in the
  core package, and the translation, the storage and the emission live in `di-effect-data`.
- No Rust engine exists. The tracked tree holds no Rust source, no `Cargo.toml` and no maturin
  configuration, and the Rust canonicalizer package was removed on 2026-05-11 (`2d387b82c`). One
  IR executor exists, `DuckDBEngineAdapter.execute_pipeline` in the adapters package, and no
  package module constructs a `DuckDBEngineAdapter`. A probe ran it through `IRRunner` on a DuckDB
  connection in memory, and it returned a mapping with one entry per step. DolphinDB was not
  probed.

Two capability specs under `openspec/specs/` state more than the code does, and this record no
longer names them as its owner. `openspec/specs/pipeline-ir/spec.md` requires every IR emission to
be wrapped in an audit envelope with origin, timestamp and schema version that includes `cas_hash`
and `governance_stage`; the emitted mapping has none of them. `openspec/specs/ir-governance/spec.md`
requires Rust-backed hashing through `di-effect-ir-canonicalizer` and `canonicalize_ir`; a search of
`packages`, `tests` and the root manifest finds neither name, and finds `canonicalize_value` in
three files.

The original record named the page `docs/operations/registry-guide.md` as the document registry.
The page described itself as a view generated from `docs/_meta/registry.toml`. That data file was
removed on 2026-11-15 (`34d275574`) and the page itself the same day (`735c586c9`). The link to
the page is dropped, the rule stays as the record wrote it, and no page stands behind it today.

Two test modules cover the two paths, and neither was run for this review:
[`test_pipeline_ir.py`](../../tests/unit/di_effect_data/ir/test_pipeline_ir.py) calls
`emit_pipeline_ir`, and
[`test_ir_runner.py`](../../tests/unit/di_effect_data/ir/execution/test_ir_runner.py) exercises
`IRRunner`.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the effect architecture,
[DR-0023](dr-0023-result-type-definition.md) for the Result type,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts,
[DR-0028](dr-0028-error-channel-policy.md) for the error channel,
[DR-0034](dr-0034-pipeline-dsl-specification.md) for the pipeline DSL and
[DR-0035](dr-0035-orchestration-adapter-contract.md) for the orchestration adapter contract.

Revisit if an execution backend needs another logical IR or audit identity, or content-addressed
evidence cannot trace the same plan across the supported engines.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record changed
as follows:

| Version | Date       | Class    | Change                                           |
| ------- | ---------- | -------- | ------------------------------------------------ |
| 1.1     | 2026-02-27 | Amended  | Remove dual-path IR modes; IR emission mandatory |
| 1.0     | 2026-02-26 | Accepted | Initial IR foundation and audit envelope         |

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
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0037: Unified IR Foundation and Audit Envelope

## Context

The data platform runs on a deterministic spec, plan and runner substrate for pipeline execution
and adapter parity. As integrations spread across engines, consistent semantics and auditability
require one IR truth independent of any execution backend.

Governance requirements in quantitative platforms demand immutable, traceable execution evidence
and a strict separation between business logic and policy enforcement. A unified IR substrate with a
mandatory audit envelope meets those requirements without changing core runtime semantics.

The question is what the minimal, deterministic IR substrate is that enables cross-engine execution
and audit-grade governance. Three invariants bound the answer:

- Semantic invariant: one IR form is the canonical record of a pipeline and its query steps.
- Determinism invariant: canonical encoding and hashing are stable for identical input.
- Governance invariant: every compile emits an audit envelope bound to the stored IR hash.

The substrate has to provide four artifacts:

- Pipeline IR: a canonical representation of pipeline structure and metadata.
- Query IR: a logical record of the SQL steps, in the format `sql.steps`: each step's resource
  reference, dialect, mode, parameters and SQL text.
- An audit envelope with the keys that `pipeline-ir` "Mandatory Audit Envelope" names; a caller
  cannot add or replace one.
- Content-addressable storage, hash-addressed, for the IR and audit payloads.

It rests on three assumptions:

- The implementation is in Python.
- A Substrait logical plan would join the Query IR as a format of its own beside `sql.steps`; none
  is built.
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
  owns them and is their reference; no page mirrors it.
- The record sets no performance budget of its own; the
  [benchmark guide](../guides/perf/benchmarks.md) holds the targets that apply.

## Decision

The extension introduces a unified IR foundation: a Pipeline IR, the canonical record of the
spec, and a logical Query IR, with a mandatory audit envelope, stored in content-addressable
storage. The IR is emitted at every compile, as evidence of what was compiled and as the input of
the projections that read it; steps run from their callables through the `Injector`, not from the
IR. One pipeline IR form exists: the mapping that `build_pipeline_ir` builds and
`emit_pipeline_ir` stores and binds to the envelope.

Each invariant has one guarantee:

| Invariant             | How the design guarantees it                               |
| --------------------- | ---------------------------------------------------------- |
| Semantic invariant    | One pipeline IR form, the stored mapping, records the spec |
| Determinism invariant | Canonical encoding and stable hashing                      |
| Governance invariant  | Every compile emits an audit envelope                      |

Each component maps to one data structure:

| Component      | Data structure                                        | Reason                                    |
| -------------- | ----------------------------------------------------- | ----------------------------------------- |
| Pipeline IR    | canonical JSON with a schema                          | Deterministic pipeline semantics          |
| Query IR       | a logical record of the SQL steps, format `sql.steps` | Engine-neutral record of relational steps |
| Audit envelope | a structured payload with required keys               | Governance and traceability               |
| CAS artifact   | hash-addressed JSON or bytes                          | Immutable evidence                        |
| IR enforcement | always-on IR emission                                 | Remove the migration switches             |

Two rules follow:

- The core runtime stays unchanged, and all IR work is extension-level.
- Query IR is logical-only in the initial phase, and a physical plan belongs to the engine.

IR emission is mandatory and attached to every compile and export. There is no IR mode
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

- Unified semantics: one IR form records the spec for every adapter and engine.
- Auditability: a hash-addressed artifact gives a deterministic trace and replay.
- Enforcement: IR emission is mandatory at every compile, which keeps the evidence from drifting.

It carries three risks:

| Risk                        | Impact            | Level  | Mitigation                           |
| --------------------------- | ----------------- | ------ | ------------------------------------ |
| Adapter complexity          | Increased effort  | Medium | Stage IR rollout, limit scope        |
| Logical query coverage gaps | Partial evidence  | Medium | Use compute units for gaps           |
| Governance overhead         | Slower onboarding | Medium | Tooling and defaults for base policy |

The record estimates cost and scope:

- Development cost: a medium to high initial investment, with less drift over the long term.
- Maintenance cost: medium, driven by adapter updates and schema evolution.
- Impact scope: [di-effect-data](../../packages/di-effect-data/README.md),
  [di-effect-governance](../../packages/di-effect-governance/README.md) and the adapters.

The boundary of the record:

- It introduces an extension-level IR substrate and audit envelope in
  [di-effect-data](../../packages/di-effect-data/README.md);
  [di-effect-governance](../../packages/di-effect-governance/README.md) reads the emitted IR and its
  envelope in its audit and lineage helpers.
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
- The pipeline IR builder:
  [`ir/translation/pipeline.py`](../../packages/di-effect-data/src/di_effect_data/ir/translation/pipeline.py).
- The local content-addressable storage:
  [`ir/storage/cas.py`](../../packages/di-effect-data/src/di_effect_data/ir/storage/cas.py).
- The runner, which runs the step callables:
  [`pipeline/plan/runner.py`](../../packages/di-effect-data/src/di_effect_data/pipeline/plan/runner.py).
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

The review of 2026-11-15 found six differences. By 2026-11-30 the code was repaired or the
decision above was amended, and these facts hold now:

- `PipelineRunner.run_plan` runs `plan.computations`, which the compiler builds from the step
  callables of the spec, and never reads `plan.ir`. The compiler stores the emitted artifacts on
  the plan, the orchestration plan copies them into its payload, and the two governance helpers
  read the IR and its envelope. The IR-first runner, the typed `PipelineIR` and `AuditEnvelope` of
  the core and the IR methods of the DuckDB adapter left, so all IR work is in the extensions.
- One spec yields one pipeline IR form: the mapping of `build_pipeline_ir`, which emission stores
  and whose stored hash the envelope carries.
- `build_ir_envelope` writes only the keys that `pipeline-ir` "Mandatory Audit Envelope" names and
  takes no caller-supplied mapping.
- The Query IR records its format as `sql.steps`. The delta of the Change
  `decision-record-amendments` removes the `pipeline-ir` requirement "Substrait-Based Logical Query
  IR" as target design: no Substrait plan is built, and one would join as a format of its own beside
  `sql.steps`. The target architecture contract of `di_effect_data.platform` declares Substrait a
  logical artifact and DolphinDB execution native, as `ir-governance` "Substrait Logical Boundary"
  states.
- No Rust engine exists: the tracked tree holds no Rust source and no `Cargo.toml`, and the Rust
  canonicalizer package was removed on 2026-05-11 (`2d387b82c`). The `ir-governance` requirements
  on Rust-backed hashing, "REQ-IR-002" and "Bit-Identical Recursive Sorted Hashing", are removed by
  the delta of the Change `tooling-core-runtime-convergence`.
- The document registry that a constraint of the record named, `docs/operations/registry-guide.md`
  with its data file `docs/_meta/registry.toml`, was removed on 2026-11-15 (`34d275574`,
  `735c586c9`), and the constraint left the record.

[`test_pipeline_ir.py`](../../tests/unit/di_effect_data/ir/test_pipeline_ir.py) covers emission; it
was not run for this review.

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

| Version | Date       | Class    | Change                                                                             |
| ------- | ---------- | -------- | ---------------------------------------------------------------------------------- |
| 1.2     | 2026-12-01 | Amended  | IR records the spec in one form; envelope keys from pipeline-ir; no Substrait plan |
| 1.1     | 2026-02-27 | Amended  | Remove dual-path IR modes; IR emission mandatory                                   |
| 1.0     | 2026-02-26 | Accepted | Initial IR foundation and audit envelope                                           |

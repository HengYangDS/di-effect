---
subject: di-effect:guides:data-platform:ir-execution-architecture
role: explanation
state: active
relations:
  part_of: README.md
---

# Data Platform - IR Execution Architecture

Every compilation of a pipeline writes an intermediate representation (IR) of it: a canonical JSON
document of the pipeline, a second one for its SQL steps, and an audit envelope that names their
hashes. The reasons are in
[DR-0037](../../decisions/dr-0037-ir-foundation-and-audit-envelope.md); this page describes the
code in `di_effect_data.ir`.

---

## Artifacts

`emit_pipeline_ir(spec, ...)` in `di_effect_data.ir.execution.emit` returns a mapping with four
entries:

| Entry           | Content                                                                          |
| --------------- | -------------------------------------------------------------------------------- |
| `payload`       | the pipeline IR                                                                  |
| `cas`           | the hash and the path of the stored pipeline IR                                  |
| `query_logical` | the query IR with its hash and path, or `None` when the pipeline has no SQL step |
| `envelope`      | the audit envelope                                                               |

The pipeline IR is built by `build_pipeline_ir` and has the fields `schema_version` (1), `name`,
`mode`, `schedule`, `owner`, `tags`, `metadata`, `edges`, `order`, `roots`, `steps` and, when the
spec has one, `run_context`. Each step carries `name`, `inputs`, `outputs`, `retries`,
`timeout_s`, `tags` and `metadata`.

The query IR is built by `build_query_logical_ir` for the steps whose `resource.type` is `sql`. It
has `schema_version` (1), `format` and `steps`. The format is the fixed text
`substrait.logical.placeholder`: the document records the SQL of each step, it is not a Substrait
plan. A step entry carries `step` and, when present, `resource.uri`, `resource.pack`,
`resource.cid`, `sql.dialect`, `sql.mode`, `sql.params`, `sql.text.hash` and `sql.text`.

The audit envelope is built by `build_ir_envelope`:

| Field                     | Present                                 |
| ------------------------- | --------------------------------------- |
| `pipeline.ir.hash`        | always                                  |
| `policy.profile`          | always                                  |
| `policy.registry.version` | always                                  |
| `release.version`         | when the pipeline metadata has it       |
| `run_id`                  | when the spec has a run context         |
| `query.ir.logical.hash`   | when a query IR was written             |
| `query.ir.physical.hash`  | only when a caller passes it; none does |
| `engine.target`           | only when a caller passes it; none does |
| `engine.version`          | only when a caller passes it; none does |

---

## Canonical Form and Storage

`canonicalize_value` in `di_effect_data.ir.storage.canonical` turns a payload into plain values
with a stable order. A document is serialized with sorted keys and hashed with SHA-256; the hash
is written as `sha256:<digest>`. The same spec always gives the same hash.

`write_cas_json` stores a document under its digest:

- `pipeline-ir/<digest>.json`
- `query-ir-logical/<digest>.json`

The root directory is `var/artifacts/ir-cas` relative to the working directory. Set
`DI_EFFECT_IR_CAS_ROOT` to store the documents elsewhere.

---

## Where IR Is Emitted

- `PipelineCompiler.compile_spec` emits the IR and puts the mapping on `PipelinePlan.ir`.
- `compile_orchestration_plan` emits the IR and puts it on `CompiledOrchestrationPlan.ir`; every
  adapter export carries it under `ir`.

Emission cannot be switched off. A failure raises `RuntimeError("IR emission failed")` and the
compilation stops. Because every compilation writes files, a process that compiles pipelines
writes into `var/artifacts/ir-cas` of its working directory unless the variable is set.

```python
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.compiler import compile_pipeline


@step(outputs=("raw",))
def extract() -> list[dict[str, object]]:
    return []


spec = pipeline("orders", metadata={"release.version": "v1"}).steps(extract).build()
plan = compile_pipeline(spec)
envelope = plan.ir["envelope"]
assert envelope["pipeline.ir.hash"] == plan.ir["cas"]["hash"]
assert envelope["release.version"] == "v1"
assert plan.ir["query_logical"] is None
```

---

## Running From IR

A first form of execution from IR exists:

- `IRRunner` in `di_effect_data.ir.execution.runner` translates a spec with
  `translate_spec_to_ir` and hands the result to an adapter that implements `execute_pipeline`.
- `DuckDBEngineAdapter` in `di_effect_adapters.database.execution.duckdb` is such an adapter. For
  a SQL step it executes the SQL text on a DuckDB connection; any other step yields `None`.
- `ParityHarness` in `di_effect_data.ir.execution.parity` compares two result mappings step by
  step and reports the differences.

`tests/unit/di_effect_data/ir/execution/test_ir_runner.py` covers the three. No pipeline runner or
orchestrator adapter of the product uses this path: local runs and projections execute the step
callables, not the IR.

---

## Target Design

The following is target design. None of it exists:

- a Substrait logical plan in place of the placeholder format, and a physical plan after it;
- an engine adapter beyond DuckDB, and parity checks that gate a run;
- a validation gate that refuses a run whose audit envelope is incomplete;
- a canonicalizer in Rust with a DataFusion adapter;
- a compute unit manifest generated from the pipeline IR.

DolphinDB steps are not part of the query IR.

### The Query IR Is One Band

Target: an IR is the kit's own portable form between what the data means and the mechanism that
runs it, and the query IR is one case of it. It covers one band of the lowering: a dataset or
feature contract lowers to the query IR, which states the relational intent inside a pipeline
segment; the query IR lowers to an execution IR, which binds one artifact to one runtime; the
engine then receives its own plan, SQL text or script.

Target roles of the tools in that band:

- Ibis is a candidate for writing relational expressions and compiling them for a backend.
- SQLGlot normalizes SQL and translates between dialects.
- Substrait is the portable form in which a relational plan is exchanged.
- DuckDB, DataFusion, Polars and DolphinDB execute a plan, or serve as the second engine of a
  parity check.

None of them decides what a dataset means, how a point-in-time read works or what identifies a
feature. No package manifest declares Ibis, SQLGlot or Substrait.

### IR Families of the Target

Target: beside the pipeline IR and the query IR the design names further families, one for each
kind of meaning that the kit would own and hand to a mechanism. The table groups its sixteen
names; the last column is what the design refuses as the owner of that meaning.

| Family                               | What it would own                                                                                                                          | Refused as its owner                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------- |
| Data source                          | identity, licence, service level and connectivity of a source                                                                              | a connector's configuration                                               |
| Dataset                              | identity, schema, point-in-time rule, freshness and quality of a dataset                                                                   | a warehouse table                                                         |
| Pipeline graph                       | the topology of the data and the dependencies of the steps                                                                                 | a scheduler's DAG                                                         |
| Query                                | the relational intent inside a pipeline segment                                                                                            | no owner is refused; the query IR must not grow into the IR of everything |
| Execution                            | the binding of one artifact to one runtime                                                                                                 | a vendor payload used as the source                                       |
| Feature, label                       | the identity of a feature with its join, lag, window and null rules; the definition of a label with its horizon and leakage guard          | a feature store; the output of a notebook                                 |
| Training, model                      | the data, algorithm, seed and resources of a training run; a model with its metrics and promotion rule                                     | a model registry                                                          |
| Backtest, signal, portfolio and risk | the universe, calendar, costs and constraints of a backtest; the meaning and freshness of a signal; allocation, risk and compliance limits | a backtest engine; a service payload; a broker or order system            |
| Service boundary                     | the boundary of an API, an SDK or a protocol                                                                                               | a transport schema                                                        |
| Carrier publication, native hot path | the contract of a published file or protocol; layout, data type, update epoch, memory sharing and fences of a hot array                    | a carrier; the conventions of a raw file                                  |
| Evidence                             | references to lineage, telemetry, quality and provenance                                                                                   | a dashboard or a portal                                                   |

Of these families the code holds two, in the forms this page describes: the pipeline IR, and the
query IR, whose format is still the placeholder. Beside them it holds the audit envelope. No
package holds a type for any other family. The families for features, models, backtests and trading
belong to profiles that no Change plans; the section "Target: Further Profiles, Not Planned" of the
[quant blueprint](quant-platform-blueprint.md) names them.

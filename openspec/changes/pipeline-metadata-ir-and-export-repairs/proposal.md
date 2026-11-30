# Proposal: Repair Pipeline Metadata, IR And Export

## Why

This is group D of the Change `ruling-and-code-repairs`, which leaves it as a Change of its own
(decision 21). It repairs the metadata validation, the pipeline IR and its audit envelope, the policy
resolution and the SQL modes of `di-effect-data` and `di-effect-adapters`, and the orchestration export
of `di-effect-orchestration`, where the code breaks a ruling in force or where the judgment of
2026-11-28 found a third form better than both the code and the record. Unit, finding, decision and
item numbers are those of the study `docs/research/ruling-and-code-differences.md` and its pages. Each
row was read again on 2026-11-30 at `dev` commit `7186bb580`, and each still holds:

- `validate_metadata` returns no issue for an empty mapping, so a pipeline without metadata passes the
  `governance` profile, which requires `audit.sink` and `ownership.team` (U9).
- A pipeline has two IR forms: the typed IR of the core, with `IRRunner`, `translate_spec_to_ir`,
  `ParityHarness` and the IR methods of `DuckDBEngineAdapter`, beside the stored mapping that emission
  writes. `build_ir_envelope` applies a caller's `extra` last, so it can replace `pipeline.ir.hash`; the
  accepted requirement asks for envelope fields that the emitted envelope does not carry; and the
  registry declares `pipeline.ir.hash` and two query hashes as metadata that an author sets, which
  twelve example modules set to a dummy value and the data map copies into its lineage (U10, item 4).
- An event export without `event.id` takes the context's run id, or else the event name, as its run
  key, and the Dagster sensor falls back to the event name; `derive_run_id` of the orchestration
  export, which nothing calls, invents `event:<name>` (U11).
- The policy registry is parsed at import, and the parser accepts fields that it does not know; the
  appendix guide copies the registry's 168 keys into a table by hand (U12).
- The two specs of the hot-path example raise under the strict compile that their helpers use: three
  DolphinDB sinks name neither `sink.path` nor `resource.uri`, one step names the sink type `metrics`,
  which no sink has, `dataset.id` names a dataset that no step of the pipeline produces, and five
  explicit edges repeat what the inputs and outputs imply (O1).
- Step resolution reports a lower-bound issue whenever both values are present, whether or not one
  was lowered (O2).
- The registry names the read mode of `sql.mode` `extract`; the runner names it `fetch` and defaults
  to it (O3).
- `sql_step` and `dolphindb_step` build steps whose callable does nothing, and no runner executes
  them, locally or exported (O5).

The judgment of 2026-11-28 adds the rest of this group: one pipeline IR form, the stored mapping
(item 4); one declared strictness default that `strict=` overrides (item 14); edges canonical when the
graph is built (item 15); metadata values normalized once, where they enter, with a blank required
value counted as missing (item 16); and a query IR format label that names what the IR carries
(item 24).

The owner's answer of 2026-11-30 to the first of the two entries of U18's per-module judgement that
group A deferred adds one more (decision 10): `di_effect_orchestration.stream.kafka` and `.rabbitmq`
build broker clients outside `di-effect-adapters`, which holds the bindings to brokers, and the Kafka
source of `di-effect-data` and the Kafka publisher of `di-effect-adapters` each build a Kafka client of
their own, so three registries and three manifests declare kafka-python.

## What Changes

- A pipeline without metadata is checked against its profile like any other (U9).
- The typed IR of the core leaves: `di_effect_core.ir`, `translate_spec_to_ir`, `IRRunner`,
  `ParityHarness` and `DuckDBEngineAdapter`, with their tests. The stored mapping that
  `build_pipeline_ir` builds and `emit_pipeline_ir` stores is the one pipeline IR form. The guide's
  section on running from IR becomes target design (item 4).
- The audit envelope holds only the keys that the emitter writes from the stored payload:
  `build_ir_envelope` loses `extra`, `query_physical_hash`, `engine_target` and `engine_version`, and
  `emit_pipeline_ir` loses `extra`. The three IR hash keys leave the registry, whose version becomes
  3.0.0; the twelve example modules drop their dummy hash; and the data map takes both hashes from
  the payloads that emission stores, through one digest function of the store (U10).
- An event trigger's run key comes from `event.id`, with `event.partition` when present, and from
  nothing else; without `event.id` the run key is `None`, and the run id comes from the context or
  `run.id`. The Dagster sensor passes the run key as it is, and `derive_run_id` of the orchestration
  export leaves (U11).
- The registry parser refuses a field that it does not know, at the top level and in a key entry, so
  the load at import is the one strict check; the appendix guide's table of keys leaves the page,
  which points to the registry (U12, decision 19).
- The two hot-path specs compile under `strict=True` with no issue: the DolphinDB sinks name their
  JSON fallback `sink.path`, the monitor step declares no sink type, `dataset.id` names the dataset
  that the pipeline publishes, and the implied edges leave (O1).
- A lower-bound issue is reported only when a step's value is lowered to the pipeline's (O2).
- The read mode of `sql.mode` is `extract`, and the default; `fetch` is refused. `run_sql_step` checks
  the mode through `resolve_sql_mode` (O3, decision 14).
- `sql_step` and `dolphindb_step` leave the pipeline DSL, with the guide sections that instruct them;
  the metadata keys that they write stay, since sources, sinks and the policy rules read each of them.
  The guide shows a step whose own callable runs its SQL through `run_sql_step`, if that form runs
  (O5, decision 15).
- The registry declares `strict = false`, the one default for strictness. Every validating surface
  takes `strict: bool | None = None` and reads the registry's value when it is `None`; `strict`
  decides only whether a warning is an error, and an error raises whatever it says, so the
  orchestration compile no longer refuses a warning by default; a profile still declares its
  required keys (item 14).
- `PipelineSpec.edges` holds the edges sorted and without repeats, so two specs of one graph are
  equal; `deterministic_edges()` leaves, and the Airflow example uses `edges` (item 15).
- One function normalizes metadata where it enters a spec, a validation or a merge's defaults: it
  strips each string value and drops a key whose string value is blank. The readers stop stripping,
  and the required-key check finds a blank value missing (item 16).
- The query IR's format label becomes `sql.steps`, the SQL steps that it carries; its module says
  where a Substrait plan would join (item 24, decision 8).
- The Kafka consumer and producer factories move to `di_effect_adapters.messaging.kafka` and the
  RabbitMQ connection factory to `di_effect_adapters.messaging.rabbitmq`; the adapters registry gains
  pika, and the adapters manifest the extra `rabbitmq`. The Kafka publisher and the Kafka source of
  `di-effect-data` build their clients through these factories. `di_effect_orchestration.stream.kafka`
  and `.rabbitmq` leave with their two registry records and the extras `kafka` and `rabbitmq` of
  `di-effect-orchestration`; the consumer module of `di-effect-data` leaves with its registry record of
  kafka-python, and its extra `kafka` installs `di-effect-adapters[kafka]` (U18, decision 10).

Out of scope: the second entry of U18's per-module judgement that group A deferred, the pipeline
connectors of `di-effect-data`, which is put to the owner before it changes (decision 10); an answer
that comes while this Change is open brings it in by an amendment of this Change, and otherwise it
becomes a Change of its own. The first entry, the broker bindings, came in by the owner's answer of
2026-11-30. Also out of scope: the wording of the decision records, which the Change
`decision-record-amendments` amends after this Change lands, beyond their links to the files that
leave; the requirements `pipeline-ir` "Substrait-Based Logical Query IR" and `ir-governance`
"Substrait Logical Boundary", which that Change restates (U17); and the DolphinDB source and sink
themselves, which `dolphindb-adapter-repairs` holds.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: "Mandatory Audit Envelope" is restated to the keys that the emitter writes (U10).
- `data-platform`: "Generic Multi-Source Fusion and Substrait Support" is restated once and renamed
  "Generic Multi-Source Fusion": its sentence on IR-first execution on DuckDB leaves with that path
  (item 4), and it keeps no Substrait claim, since the code builds none (item 24, decision 8).

## Impact

- Behaviour that a caller sees: a pipeline without metadata gets the missing-key issues of its
  profile; the envelope's keys are fixed, and `emit_pipeline_ir(extra=…)` is a `TypeError`; the
  registry's version is 3.0.0 and it no longer knows the three IR hash keys, so metadata that sets
  one gets an unknown-key issue; an event export without `event.id` has no run key; a registry with
  an unknown field does not load; `sql.mode = "fetch"` is refused and an unset mode reads `extract`;
  the orchestration compile returns its warnings in the plan unless a caller passes `strict=True`,
  and raises for an error whatever `strict` says; `MetadataRegistry(...)` and
  `MetadataRegistry.allow_all_registry()` require `strict=`; `PipelineSpec.edges` is sorted; a blank
  metadata value is dropped where it enters, so it no longer shadows a value of lower precedence or
  gets a type error; the query IR's format label changes, and with it the stored hash of every query
  IR; the broker client factories are imported from `di_effect_adapters.messaging`, and
  `di-effect-adapters[kafka]` or `[rabbitmq]` installs their client libraries. Removed:
  `di_effect_core.ir`, `translate_spec_to_ir`, `IRRunner`, `ParityHarness`, `DuckDBEngineAdapter`,
  `sql_step`, `dolphindb_step`, `deterministic_edges()`, `derive_run_id`, `SQL_MODE_FETCH`, the
  four envelope parameters, `di_effect_orchestration.stream.kafka` and `.rabbitmq`,
  `di_effect_data.io.streaming.kafka.consumer`, and the extras `kafka` and `rabbitmq` of
  `di-effect-orchestration`. The changelog's Unreleased section names each.
- Files: the modules of `di-effect-data`, `di-effect-adapters`, `di-effect-orchestration` and the
  typed IR of `di-effect-core` that the design names; the registry; the manifests of
  `di-effect-adapters`, `di-effect-data` and `di-effect-orchestration`, the root manifest's service
  test group and the lock; the hot-path, quant, governance and database ingestion examples and the
  twelve example modules that set a dummy hash; the guide pages and decision-record links that the
  design names; the delta of the active Change `tooling-core-runtime-convergence` that adds a
  requirement for the parity harness, and the proposals of `ruling-and-code-repairs` and
  `decision-record-amendments`, each amended in a commit of its own.
- Shared with group E, `dolphindb-adapter-repairs` and `data-platform-companion-services`: the design
  names each file that this Change and another change.

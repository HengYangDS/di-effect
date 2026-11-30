# Design: Repair Pipeline Metadata, IR And Export

## Context

See `proposal.md` for why and what. The facts below were read on 2026-11-30 at `dev` commit
`7186bb580`; paths are under `packages/di-effect-data/src/di_effect_data/` unless they name a package
or start at the repository root, and the registry is `pkgdata/policy/registry.toml`.

- Profiles. `validate_metadata` (`metadata/validation/workflow.py`) returns at once when the mapping is
  empty. `_validate_required_keys` skips a required key whose scope differs and tests
  `key not in metadata`, so a blank value passes. The registry's `governance` profile requires
  `audit.sink` and `ownership.team`; `base` requires nothing. `PipelineSpec.validate` and
  `StepSpec.validate` (`pipeline/spec/core.py`) call it, and `compile_orchestration_plan`
  (`di-effect-orchestration`, `runtime/compilation.py`) calls them.
- Two IR forms. `di_effect_core.ir` (six modules and its `__init__`, 247 lines) holds a typed IR with
  `compute_cas_hash` and an `AuditEnvelope`; `ir/translation/builder.py` translates a spec to it,
  `ir/execution/runner.py` (`IRRunner`) runs it and discards its envelope, `ir/execution/parity.py`
  (`ParityHarness`) compares two runners, and `DuckDBEngineAdapter` (`di-effect-adapters`,
  `database/execution/duckdb.py`) holds only its IR methods. No product runner uses any of them.
  The stored form is the mapping of `build_pipeline_ir` (`ir/translation/pipeline.py`), which
  `emit_pipeline_ir` (`ir/execution/emit.py`) writes through `write_cas_json` (`ir/storage/cas.py`);
  `compile_pipeline` and `compile_orchestration_plan` call it.
- Envelope. `build_ir_envelope` (`ir/translation/envelope.py`) writes `pipeline.ir.hash`,
  `policy.profile`, `policy.registry.version`, and `release.version`, `run_id` and
  `query.ir.logical.hash` when present; it takes `query_physical_hash`, `engine_target`,
  `engine_version` and `extra`, which no caller passes, and applies `extra` last. The accepted
  requirement asks for origin, timestamp, schema version, `cas_hash` and `governance_stage`, which
  only the typed IR's discarded envelope has. The registry declares `pipeline.ir.hash`,
  `query.ir.logical.hash` and `query.ir.physical.hash` as metadata; twelve example modules set
  `pipeline.ir.hash` to a dummy text; `_collect_lineage_edges` (`artifacts/snapshots/data_map.py`)
  copies the spec's value and a step's `query.ir.logical.hash` into each lineage edge. No package
  reads `query.ir.physical.hash`.
- Run key. `_event_run_key` (`runtime/compilation.py`) takes `event.id`, else the context's
  `run_id`, else the event name, and adds `event.partition`; `_derive_run_id` returns the run key for
  an event trigger. The Dagster sensor (`platforms/dagster.py`) uses
  `trigger.run_key or trigger.event`. `derive_run_id` (`runtime/export.py`) has no caller and writes
  `event:<name>`.
- Registry. `load_policy_registry` (`metadata/registry/defaults.py`) runs at import with
  `tomllib.loads`; the parser (`metadata/registry/catalog.py`) refuses a wrong shape, key, scope,
  type, purpose or enum, and accepts a field it does not know. The file has the top-level fields
  `version`, `profiles` and `keys`, a profile has `required`, and a key has `key`, `scope`, `type`,
  `purpose`, `example` and, for 21 keys, `enum`. `docs/guides/data-platform/appendix.md` copies the
  168 keys into a table.
- Hot path. A probe at the base compiled the two specs of `examples/data_platform/hot_path/pipeline.py`
  with `strict=False`. The L1 skeleton gave a warning for five edges that the inputs and outputs
  imply, a warning that `dataset.id` `ds://market/minute_rt` is not a dataset of the pipeline, an
  error for each of its two DolphinDB sinks without `sink.path` or `resource.uri`, and an error for
  the sink type `metrics`. The reconcile spec gave one error, for `pit_finalize`. The DolphinDB sink
  (`io/connectors/registration/database/dolphindb/sink.py`) runs a script through a client, which
  needs `resource.uri`, or writes a JSON file at `sink.path`.
- Lower bounds. `resolve_step_metadata` (`policy/resolution/step.py`) appends the backfill and the
  timeout issues outside the `if` that tests whether the value was lowered.
- SQL mode. `resolve_sql_mode` (`di-effect-adapters`, `database/sql/execution/modes.py`) defaults to
  `fetch` and accepts `execute` and `fetch`; `run_sql_step` (`dispatch.py`) checks the mode again with
  its own message. The registry's enum for `sql.mode` is `extract` and `execute`.
- Step builders. `sql_step` and `dolphindb_step` (`pipeline/dsl/steps.py`) build a `StepSpec` whose
  callable is `_noop_step`; `extract_step` and `load_step` use `_noop_step` too. Each key that the two
  builders write has a reader: the sources and sinks, the query IR, and the policy rules of
  `metadata/policy/scopes/step.py`.
- Strictness. Eleven surfaces default `strict` to `False` and the two orchestration compiles to
  `True`; the registry declares none. `PolicyContext` of `di-effect-core` carries `strict` with a
  default, and the package's one constructor passes it.
- Edges. `PipelineSpec` keeps `edges` in the order given, or sorted when inferred, and computes a
  sorted copy for `deterministic_edges()`; the builder passes sorted edges.
- Normalization. `_optional_str` of `runtime/compilation.py` strips a value and reads a blank as
  `None`, in 25 places; `pipeline/spec/core.py` strips `dataset.id` and `release.version`,
  `ir/query/logical.py` strips each field it copies, and `derive_run_id` strips. `AdapterContext`
  normalizes its own fields where it is built. `build_bi_contract` and `build_data_api_contract`
  take a caller's mapping and refuse a blank value.
- Query IR. `build_query_logical_ir` (`ir/query/logical.py`) writes
  `"format": "substrait.logical.placeholder"`; its payload holds each SQL step's resource reference, dialect,
  mode, parameters, SQL text and its hash. `platform/target_architecture.py` names
  `substrait.logical` as the logical query artifact of the quant target architecture, a target that
  is not built.
- Broker clients. `di_effect_orchestration.stream.kafka` builds a Kafka consumer and a producer and
  `.rabbitmq` a RabbitMQ connection, each through a record of the orchestration registry
  (`runtime/integrations/registry.py`) and an extra of that package; the database ingestion example,
  three guides and the package README use them. `io/streaming/kafka/consumer.py` builds a Kafka
  consumer again, through a record of the data registry, for the Kafka source (`source.py`), and
  `_resolve_kafka_producer` (`di-effect-adapters`, `messaging/kafka.py`) builds a producer again,
  through a record of the adapters registry, for the event publisher. Three registries and three
  manifests declare kafka-python; one of each declares pika. The rest of `di_effect_orchestration.stream`
  reads a stream context from a message and needs no client library.

## Goals / Non-Goals

Goals: each ruling of U9, U10, U11, U12, O1, O2, O3 and O5 holds, each by a test that fails on the base
commit; items 4, 14, 15, 16 and 24 take the form that the judgment gave them, each with its consumers'
tests passing on the form that replaces it; the two accepted requirements say what the code does;
one package builds broker clients, as the owner answered for U18's first deferred entry.

Non-goals:

- The second deferred entry of U18 (see Open Questions).
- New behaviour beyond the rulings: no Substrait plan, no new envelope field, no new sink.
- The test `test_metadata_keys_align_with_registry`, which compares hand-kept key constants with the
  registry after the fact: a separate repair, outside this Change.
- The wording of the decision records beyond the links that break.

## Decisions

### 1. A profile checks empty metadata (U9)

The early return leaves `validate_metadata`, so an empty mapping meets the required-key check like
any other. The policy rules keep their own empty guard, since a rule has nothing to read. The two
guide sentences that say an empty pipeline is not checked are removed.

### 2. One pipeline IR form (item 4)

`di_effect_core.ir`, `ir/translation/builder.py`, `ir/execution/runner.py`, `ir/execution/parity.py`
and `database/execution/duckdb.py` of `di-effect-adapters` leave, with `test_ir_runner.py`,
`test_query_ir.py` and the test of `test_pipeline_ir.py` that drives `translate_spec_to_ir`. The
packages that only re-exported them follow. The guide's section "Running From IR"
(`docs/guides/data-platform/ir-execution-architecture.md`) moves under its target-design section.
DR-0037 and DR-0041 link or name the removed files as code, as group C did; their rulings are the
amendments Change's.

The active Change `tooling-core-runtime-convergence` adds a requirement for the parity harness to
`pipeline-ir` and points the requirement that it removes from `proof-lane-execution` to it. Its delta
loses the added requirement, and the removed one's migration says that the harness leaves with the
typed IR, in a commit of its own, as group B amended the same Change.

### 3. One digest, one envelope (U10)

`ir/storage/cas.py` gains `cas_hash(payload)`, the digest that `write_cas_json` already computes,
and `write_cas_json` calls it. `build_ir_envelope` keeps `pipeline_hash`, `query_logical_hash`,
`profile` and `registry`; `emit_pipeline_ir` keeps `registry`, `profile` and `cas_root`. The data map
computes the pipeline's digest and, when the pipeline has SQL steps, its logical query digest, once
per spec, with `cas_hash` over the payloads that emission would store, and writes both on each edge
of that spec as before. The three IR hash keys leave the registry, whose version becomes 3.0.0 since
a key leaves, and the twelve example modules drop their dummy hash. The `pipeline-ir` delta restates
"Mandatory Audit Envelope" to these keys.

Alternative: keep `extra` and let the required keys win. Rejected: no caller passes it, and a key
that a caller adds is not bound to the stored payload.

### 4. The query IR names what it carries (item 24)

The format label becomes `sql.steps`. The module's docstring says that a Substrait plan would join as
a format of its own beside this one, and that none is built. `platform/target_architecture.py` keeps
`substrait.logical`: it describes the target, not the code. The `data-platform` delta renames
"Generic Multi-Source Fusion and Substrait Support" to "Generic Multi-Source Fusion" and keeps its one
sentence on fusion, which removes the sentence on IR-first execution on DuckDB with item 4.

### 5. Metadata is normalized once (item 16)

`normalize_metadata` (`metadata/normalize.py`) strips each string value at the top level of a
mapping, drops a key whose string value is then empty, and returns the mapping that specs hold. It
is the converter of `StepSpec.metadata` and `PipelineSpec.metadata`, which every builder and
decorator reaches; `validate_metadata` applies it to the mapping that it is given, and
`merge_metadata` to its `defaults`, since both take a caller's mapping directly. Normalizing again
yields the same mapping. A blank value is therefore absent everywhere: a blank required value is
missing, and the required-key check stays `key not in metadata`; a blank value no longer shadows a
value of lower precedence, so a blank step value leaves the pipeline's or the default's in force;
and a blank typed or enum value, such as `resource.concurrency = " "` or `sql.mode = ""`, gets no
type error, since there is no value to check. The readers stop stripping: `_optional_str` of the compile becomes a
plain text conversion, and the strips of `pipeline/spec/core.py` and `ir/query/logical.py` leave.

Kept: `AdapterContext`, which normalizes its own fields where it is built; the Dagster sensor's
reader, which reads Dagster's context, not metadata; and the two contract builders, which take a
caller's mapping and refuse a blank value rather than reading it as absent.

Alternative: keep a blank value and teach the required-key check that it is missing. Rejected: every
reader would still have to read a blank as absent.

### 6. One strictness default (item 14)

The registry declares `strict = false` at its top level. `MetadataRegistry` holds it and resolves a
caller's value with `resolve_strict(strict)`, which returns the declared default for `None`. Every
surface that takes a registry takes `strict: bool | None = None` and passes it on; the surfaces that
decide by it resolve it once through their registry. `resolve_step_metadata` and
`validate_policy_semantics`, which take no registry, take `strict` as a keyword without a default, so
that their one caller passes the resolved value. `MetadataRegistry` takes `strict` without a default,
so the value is not restated in code: the packaged registry declares the package's default, the
allow-all registry takes it from the packaged one, and the parser reads a registry file that omits
the field as lenient, a rule of the file format. `PolicyContext` of `di-effect-core` keeps its own
field and default: the core cannot read the data package's registry, and the package's one
constructor passes the resolved value.

`strict` has one meaning on every surface: it decides whether a warning is an error. An error raises
on every surface that raises, whatever `strict` says; the orchestration compile raised for an error
only under `strict=True`, a second meaning, and now raises `ValueError` for an error as
`compile_pipeline` does through `assert_valid`, before it reads the graph, so a broken graph (an
edge to an unknown step, a cycle, a repeated step name) is refused with its validation message.

The value is `false`, the default of eleven of the thirteen surfaces; `true` would turn every warning
of every local run into an error. So the orchestration compile, which defaulted to `true`, now returns
its warnings in the plan, and raises for a warning only when a caller passes `strict=True`, as a CI
check does; a deployment that wants strict compiles by default loads a registry that declares
`strict = true`.

### 7. A lower bound is an issue only when it lowers (O2)

Each issue is appended inside the `if` that finds a step's value lowered to the pipeline's.

### 8. Canonical edges (item 15)

`PipelineSpec.__attrs_post_init__` sets `edges` to the sorted edges without repeats in each branch:
given, inferred and merged, or chained. `_deterministic_edges` and `deterministic_edges()` leave, and
their callers read `edges`. The redundant-edge check keeps reading the edges as given.

### 9. The hot-path example compiles strictly (O1)

The specs are repaired rather than compiled with `strict=False`: the five implied edges leave; the
DolphinDB sinks without a script name a JSON `sink.path` under the example's `var/tools/` directory,
the sink's documented path without a client; the monitor step declares no sink type, since it writes
no sink; `dataset.id` names `ds://market/minute_base`, the dataset that the L1 pipeline publishes. The
tests compile both specs with `strict=True` and find no issue. The DolphinDB source and sink
themselves are `dolphindb-adapter-repairs`'.

### 10. The read mode is `extract` (O3)

`SQL_MODE_EXTRACT = "extract"` replaces `SQL_MODE_FETCH` and is the default; `resolve_sql_mode` refuses
any other value than `execute` or `extract`, so `fetch` is refused (decision 14). `run_sql_step`
resolves the mode through `resolve_sql_mode` and dispatches on the result, so one check and one
message remain. The executor protocol keeps `fetch_path`, which names what the executor does.

### 11. The two step builders leave (O5)

`sql_step`, `dolphindb_step` and their tests leave, with the guide's helper rows and its SQL,
DolphinDB and two-source sections. No key leaves: each has a reader. Two checks that only `sql_step`
made leave with it: that `sql.dialect` matches the dialect of a `res://` identifier, and that a step
whose resource is not a `res://` identifier names a dialect. A step that calls `run_sql_step` names
its file and executor itself, and no rule reads `sql.dialect` against the identifier. Decision 15 leaves the guide's
replacement to this unit: a step whose own callable resolves its SQL resource and calls
`run_sql_step` with an executor. It ran once against an in-memory SQLite database through the ADBC
executor and returned the rows, so the guide shows it.

### 12. The run key comes from `event.id` (U11)

`_event_run_key` returns `None` without `event.id`. `_derive_run_id` returns the run key when there is
one and otherwise reads the context's run id, then `run.id`, as for any trigger, so it never takes the
event name. The Dagster sensor passes `trigger.run_key` as it is, and `derive_run_id` leaves.

### 13. One strict registry load (U12)

The parser refuses a field that it does not know: at the top level (`version`, `strict`, `profiles`,
`keys`), in a profile (`required`) and in a key (`key`, `scope`, `type`, `purpose`, `example`,
`enum`). The load at import is then the one strict check: every test run and every import of the
package runs it, and a unit test shows that it refuses an unknown field at each level. The appendix
guide's table of keys leaves, and the page and the three pages that point to the table point to the
registry file (decision 19).

### 14. One owner of broker clients (U18, decision 10)

The owner decided on 2026-11-30 that the broker bindings move to `di-effect-adapters`, which holds
the bindings to databases, object stores, caches and brokers. `messaging/kafka.py` of
`di-effect-adapters` gains `create_kafka_consumer` and `create_kafka_producer`, and a new
`messaging/rabbitmq.py` holds `create_rabbitmq_connection`, each with the signature and the checks
that it had. The adapters registry's Kafka record lists the consumer beside the producer, and a new
record holds pika, with the extra `rabbitmq`. The publisher builds its producer through
`create_kafka_producer`, and the Kafka source of `di-effect-data` imports `create_kafka_consumer`,
so the data consumer module and the data registry's Kafka record leave. The data extra `kafka` stays
as an install alias that lives only in the manifest: it holds `di-effect-adapters[kafka]`, so that a
reader of Kafka input installs it by its own name, while the requirement on kafka-python, its record
and its probe are written once, in `di-effect-adapters`. Unlike the extra `stdlib` of
`di-effect-observability`, it needs no record or probe of its own, because `di-effect-adapters` is a
main dependency of `di-effect-data` and its probe guards kafka-python; the test of the data manifest
declares the alias and checks that it names an extra that the adapters registry holds. The
publisher's error for a module without `KafkaProducer` becomes the factory's,
`kafka KafkaProducer not callable`. The two orchestration modules, their registry records and the
two extras leave; the stream context stays. The service tests' group installs the two extras of
`di-effect-adapters`, and the lock follows. The unit, integration and service tests of the three
factories move with them, and the optional-SDK contract test reads the two Kafka factories from
their new module.

## Who Relies On What Changes

- Examples: `hot_path/pipeline.py` (O1); `quant/_daily_factor_pipeline/_airflow/pipeline.py`, which
  read `deterministic_edges()` to give every edge of its base spec again and now gives only its own
  two kinds of edge (items 14 and 15); the twelve modules with a dummy hash (U10); the governance and
  fundamental PIT runners, which emit the envelope unchanged.
- Tests: those of the removed modules leave; the tests of the envelope, the export payloads and their
  snapshot, the adapters' four edge tests, the property test of edges, the two hot-path test modules,
  the quant Airflow test, the SQL mode and dispatch tests, the step-builder tests, the step-resolution
  test and the registry tests follow.
- Guides under `docs/guides/data-platform/`: `dsl.md`, `appendix.md`, `adapters.md`,
  `ir-execution-architecture.md`, `spec-plan-runner.md`, `quant-platform-blueprint.md`,
  `data-platform-overview.md`, `README.md`, `connectors/sql-and-dolphindb.md`,
  `connectors/quant-daily-e2e.md`, `operations/governance-and-compliance.md` and
  `operations/hot-path-sla-5s.md`; `docs/guides/reference/glossary.md`.
- Broker clients (Decision 14): `examples/data_platform/ingestion/_database/demo.py`; the guides
  `data-platform/adapters.md`, `data-platform/connectors.md`,
  `data-platform/ecosystem-integration-mechanisms.md` and `usage/application-patterns.md`; the READMEs
  of `di-effect-orchestration` and `di-effect-adapters`; the factories' tests, the data Kafka tests,
  the optional-SDK contract test and the registry tests of the three packages.
- Records: DR-0037 and DR-0041, for links only. DR-0041:241 lists `di_effect_orchestration.stream`
  among provider-named modules outside `di-effect-adapters`; `decision-record-amendments` amends it.
- Other Changes: the delta of `tooling-core-runtime-convergence` (Decision 2); the proposals of
  `ruling-and-code-repairs`, which records that group D left it, and `decision-record-amendments`,
  which gains the record lines that this Change makes stale and its list does not name: DR-0037:216
  on the envelope's fields, the sentences of DR-0035:126, :166 and DR-0037:64 on the appendix table,
  and the list of DR-0041:241.

## Files Shared With Other Changes

- Group E: `CHANGELOG.md`; the manifests of `di-effect-adapters`, `di-effect-data` and
  `di-effect-orchestration`, the root manifest and `uv.lock`, for the extras of Decision 14.
- `dolphindb-adapter-repairs`, after this Change: the hot-path example's specs and
  `connectors/sql-and-dolphindb.md`.
- `data-platform-companion-services`, after that: the governance runner and its pipeline module,
  which lose the dummy hash.
- `decision-record-amendments`, last: DR-0037 and DR-0041.

## Risks / Trade-offs

- The compile stops refusing a warning by default. A caller that relied on that refusal gets the
  warnings in the plan instead. The repository's callers were read for it: the quant Airflow overlay
  gave its implied edges again as explicit edges, which the strict default refused, so the overlay
  gives only its seed edge and its cleanup edges, which no dataset carries, and validates strictly
  with no issue; the hot-path specs compile strictly with no issue (Decision 9).
- A blank metadata value is dropped where it enters (Decision 5). A caller that set a blank value to
  shadow a lower-precedence value, or that relied on a type error for a blank value, sees the
  difference.
- The extras `kafka` and `rabbitmq` of `di-effect-orchestration` leave (Decision 14). An installer
  that is asked for one warns of an unknown extra and installs no client library, and the factory's
  error names the missing package, `kafka-python` or `pika`, not the extra; the changelog names the
  extras of `di-effect-adapters` that install them.
- A released `di-effect-data` needs a `di-effect-adapters` that holds the factories, which 0.4.0 does
  not, and both of its floors on `di-effect-adapters` read `>=0.4.0`. Group E's item 18, which derives
  the floors from `VERSION`, raises them; this Change does not.
- Stored hashes change: the query IR's label is in its payload, so every logical query hash changes;
  the pipeline IR hash changes only where a spec's edges change order.
- The data map builds the two IR payloads once per spec, which reads each SQL step's text: a cost
  only for specs with SQL steps.

## Migration Plan

No stored data is migrated. The changelog's Unreleased section names each removed name, the
envelope's keys, the registry's version and its `strict`, the refused `fetch`, the compile's default,
the format label, and the new module and extra of each broker client.

## Open Questions

- U18, decision 10: whether each pipeline connector of `di-effect-data` is a client or a binding. It
  waits on the owner and enters this Change only by an amendment made before it lands. The first
  entry, the broker bindings, is Decision 14.

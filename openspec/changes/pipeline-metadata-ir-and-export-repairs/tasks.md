# Tasks

## 1. One IR form

- [x] 1.1 Remove `di_effect_core.ir`, `translate_spec_to_ir`, `IRRunner`, `ParityHarness` and
      `DuckDBEngineAdapter` with their tests and re-exports, move the guide's "Running From IR" under
      its target design, and unlink the removed files in DR-0037 and DR-0041; done when no package,
      example, test or page names a removed name, and the link check passes.
- [x] 1.2 Add `cas_hash` to `ir/storage/cas.py`, drop the four envelope parameters and `extra` of
      `emit_pipeline_ir`, take the data map's two hashes from `cas_hash`, remove the three IR hash keys
      from the registry at version 3.0.0 and the twelve dummy hashes from the examples; done when tests
      see one spec emitted twice give one `pipeline.ir.hash` equal to the stored hash, an envelope with
      exactly the three keys for a spec with no SQL step, `extra=` refused, and the data map's hashes
      equal to the emitted ones.
- [x] 1.3 Label the query IR `sql.steps` and say in its module where Substrait would join; done when
      the test of the label passes.

## 2. Metadata, strictness and policy

- [x] 2.1 Add `normalize_metadata`, use it as the converter of both specs' metadata, in
      `validate_metadata` and for `merge_metadata`'s defaults, and remove the strips of the compile,
      the spec and the query IR; done when tests see a value stripped once, a blank value dropped, and
      a blank required value reported missing.
- [x] 2.2 Remove the early return of `validate_metadata`; done when a test sees an empty pipeline
      mapping get the two missing-key issues of `governance`, as warnings by default and errors with
      `strict=True`, and a compile of a spec without metadata under `governance` with `strict=True`
      raise.
- [x] 2.3 Declare `strict = false` in the registry, add `MetadataRegistry.strict` and `resolve_strict`,
      give every surface that takes a registry `strict: bool | None = None`, and make `strict` a keyword
      without a default for `resolve_step_metadata` and `validate_policy_semantics`; done when tests see
      each surface follow a registry that declares `true` and a caller's `strict=` override it.
- [x] 2.4 Append the two lower-bound issues only when a value is lowered; done when tests see equal or
      higher step values give no issue and a lowered one give one.
- [x] 2.5 Make the parser refuse an unknown field at the top level, in a profile and in a key; done when
      a test sees each refused and the packaged registry load.

## 3. Graph, example and export

- [x] 3.1 Keep `PipelineSpec.edges` sorted without repeats and remove `deterministic_edges()`; done when
      a test sees two specs of one graph built with edges in different orders compare equal, and no
      package, example or test calls the removed method.
- [x] 3.2 Repair the two hot-path specs; done when tests compile both with `strict=True` and see no
      issue.
- [x] 3.3 Take the event run key from `event.id` alone, pass it unchanged to the Dagster sensor, and
      remove `derive_run_id`; done when tests see an event export without `event.id` have no run key and
      a run id that is not the event name.

## 4. SQL

- [x] 4.1 Replace `SQL_MODE_FETCH` with `SQL_MODE_EXTRACT`, default to it, refuse `fetch`, and check
      the mode of `run_sql_step` through `resolve_sql_mode`; done when tests see `extract` read rows, an
      unset mode read `extract`, and `fetch` refused by both functions with one message.
- [x] 4.2 Run once, against SQLite, a step whose callable calls `run_sql_step`; done when it runs or
      its failure is written in the design.
- [x] 4.3 Remove `sql_step`, `dolphindb_step` and their tests, and replace their guide sections with
      the form of 4.2 if it ran; done when no package, example, test or page names either builder.

## 5. Broker clients

- [x] 5.1 Add `create_kafka_consumer` and `create_kafka_producer` to `messaging/kafka.py` of
      `di-effect-adapters` and `create_rabbitmq_connection` to a new `messaging/rabbitmq.py`, with a
      pika record in the adapters registry and the extra `rabbitmq`; done when their tests pass from
      the adapters package and the adapters registry test sees the new extra.
- [x] 5.2 Build the publisher's producer and the Kafka source's consumer through the factories of 5.1,
      remove the two orchestration modules with their records and extras and the data consumer module
      with its record, make the data extra `kafka` hold `di-effect-adapters[kafka]`, move the service
      tests' group to the adapters extras and relock; done when no package, example, test or page
      imports a removed module, the registry tests of the three packages pass, and the data manifest's
      test sees the alias name an extra of the adapters registry.

## 6. Records and the whole

- [x] 6.1 Update the guide pages that the design names, removing the appendix's table of keys in
      favour of the registry file; done when the documentation gates pass and no page states the
      replaced behaviour.
- [x] 6.2 Add the changelog entry that names each removed name and each changed behaviour; done when
      it lists every bullet of the proposal's impact.
- [x] 6.3 Run the gates that run alone and the unit, property and integration suites on the lane's
      working tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Amend the delta of `tooling-core-runtime-convergence` as Decision 2 says, in a commit of its own.
- Record in the proposal of `ruling-and-code-repairs`, in a commit of its own after this Change's,
  that group D left it as this Change, and in the proposal of `decision-record-amendments` the
  record lines that the design names.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.

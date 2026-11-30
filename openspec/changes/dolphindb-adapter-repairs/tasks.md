# Tasks

## 1. The runner

- [x] 1.1 Make a script without a result a successful run in `run_dolphindb_script` and
      `DolphinDbSession.run_inline`, and make the DolphinDB source refuse a script that returns no
      result; done when the unit tests assert `None` from both and the source's refusal.
- [x] 1.2 Upload a parameter mapping that is not empty as `params` and the sink's data as `data`
      (row mappings as a pandas DataFrame), run the script with `session.run`, and `undef` what was
      uploaded after the run; remove `call_with_params`, `resolve_run_inline`, `resolve_run_file`
      and the `runScript`/`runStream` fallbacks; done when unit tests with a recording session see
      the upload, the run and the `undef` in that order, also when the script fails.
- [x] 1.3 Give `DolphinDbClient.run_script`, `DolphinDbSession` and the reuse client a keyword-only
      `data`, and pass the sink's data through it; declare `pandas` in the adapters' `dolphindb`
      extra; done when the connector tests see the data reach the client and `deptry` passes.

## 2. The configuration

- [x] 2.1 Accept only the client's `PROTOCOL_*` integers for `protocol`, compression with
      `PROTOCOL_DEFAULT` or `PROTOCOL_DDB`, and remove the `enableASYNC` alias with the factory's
      alias mechanism; done when the unit tests pass the constants and refuse a name.

## 3. Proof against the server

- [x] 3.1 Add `ddb/examples/io/read-table.dos` and `ddb/examples/io/append-rows.dos` to the examples
      pack with `di-effect resources add`; done when `di-effect resources check` passes.
- [x] 3.2 Add the four service tests of design Decision 5; done when
      `nox -s services -- tests/services/heavy` passes on the pinned image.

## 4. Records and the whole

- [x] 4.1 Add the requirement of the delta to `data-platform`, say in the two connector guides how
      a script receives `params` and `data`, and add the changelog entry; done when the
      documentation gates pass.
- [x] 4.2 Run the gates that run alone and the unit, property and integration suites on the lane's
      working tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Record in the study `docs/research/dolphindb-ecosystem.md` that the adapter recommendations
  landed.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.

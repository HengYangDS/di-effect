# Tasks

## 1. Dependencies

- [x] 1.1 Add the `archive` extra to `packages/di-effect-data/pyproject.toml` (the data package's
      `duckdb` and `pyarrow` extras and `di-effect-stdlib[filelock]`), list it in `all`, add it to
      the root `services` group, and give the data runtime registry's DuckDB entry the capability
      `archive.verify` and its pyarrow entry `archive.write`. Verify: `uv lock --check` passes and
      the registry's unit test passes.

## 2. The archive package

- [x] 2.1 Create `packages/di-effect-data/src/di_effect_data/io/storage/archive/` with `dataset`
      (column kinds, `ArchiveColumn`, `ArchiveDataset`, the Arrow schema, `PartitionDigest`,
      `ArchiveError`) and `layout` (paths and the writer lock). Verify: unit tests refuse an
      invalid identifier, an order or watermark column that is not declared, a watermark that is
      neither a timestamp nor a date, and a second holder of the lock.
- [x] 2.2 Add `encoding` with encoding v1's DuckDB rendering and the DuckDB digest over a
      partition's files. Verify: a unit test writes Parquet with DuckDB holding a rounding tie, a
      sub-second timestamp, a null integer, an empty string, a UTF-8 string and a `|` inside a
      value, and the DuckDB digest equals an independent Python rendering of the same rows.
- [x] 2.3 Add `manifest` with its byte-stable serialisation and atomic replacement. Verify: unit
      tests assert that a round trip yields the same bytes and that a canonical section other than
      the declaration's is refused.
- [x] 2.4 Add `reconcile`. Verify: unit tests over DuckDB-written partitions assert a clean
      archive, a corrupted file and a missing partition each reported, quarantined with
      `finding.json` and removed from the manifest while the other partitions stay, and a refusal
      when the manifest is absent.
- [x] 2.5 Add `export` with `ArchiveSource`. Verify: unit tests, with pyarrow replaced by a double
      that writes through DuckDB, assert over an in-memory source that a day is published and
      listed, a failure while staging leaves the archive unchanged, a staged digest that differs is
      refused, a repeated export leaves files and manifest unchanged, a changed listed day is
      refused, a day after `through` is not exported, a quarantined day is exported again, and an
      unlisted leftover directory is replaced; `tests/integration/di_effect_data/test_archive_export.py`,
      skipped without pyarrow, asserts the real library's declared file types, Hive date typing,
      byte-identical rewrite after repair, and refusal of another Arrow type.

## 3. The DolphinDB source

- [x] 3.1 Create `packages/di-effect-data/src/di_effect_data/io/connectors/database/dolphindb/archive.py`
      with `DolphinDbArchiveSource`. Verify: unit tests over a client double assert the scripts it
      sends, the refusal of a declaration that does not match the table's column types, and the
      refusal of a partition whose order is not a key.
- [x] 3.2 Add `tests/services/heavy/test_archive_export.py` against the Compose stack's DolphinDB:
      export through yesterday with the hard encoding cases, reconcile clean, export again with an
      equal manifest, corrupt a file and see it quarantined, export again and reconcile clean, and
      refuse a duplicate key and a changed published day. Verify: the test passes in
      `nox -s services -- tests/integration/di_effect_data/test_archive_export.py tests/services/heavy/test_archive_export.py`.

## 4. The schedule

- [x] 4.1 Add `examples/data_platform/archive/` declaring the bars dataset, the settings read from
      the environment, and the export and reconcile pipelines with their daily schedules; register
      it in the examples catalog and merge its Dagster projection into
      `examples/data_platform/stacks/dagster/repository.py`. Verify: unit tests assert that the
      settings refuse each missing variable by name, that the pipelines compile, and that the
      Dagster code location builds the archive's definitions through its projection bundle; the
      examples' catalog and index tests pass.

## 5. Documentation and gates

- [x] 5.1 Add `docs/guides/data-platform/archive-lake.md` (the layout, the manifest rule a reader
      must follow, the two operations, their configuration, and recovery), register it in that
      directory's README table, and add the archive to the blueprint's list of what exists. Verify:
      the relative links resolve and the documentation gate passes.
- [ ] 5.2 Run `mise run fix`, then the repository's full proof through ETHOS on the final commit,
      and verify every gate passes. The proof's gates run each session of `mise run check`: `lint`,
      `imports` and `deps` among the readiness gates, and the tests on the locked interpreter as
      `behavior`.
- [x] 5.3 Run `uv run --frozen openspec validate archive-lake-export --strict` and verify it passes.

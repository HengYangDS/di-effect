# Tasks

## 1. Dependency and catalog facts

- [x] 1.1 Add `DEPENDENCY_DUCKDB` to the data runtime registry with kind `lakehouse` and
      capabilities `ducklake.attach`, `ducklake.write`, `ducklake.read-snapshot`; add the
      `duckdb = ["duckdb>=2.0.1"]` extra to `packages/di-effect-data/pyproject.toml`, list it in
      `all`, and export the constant. Verify:
      `uv run --frozen python -m pytest tests/unit/di_effect_data/runtime/test_integration_registry.py -q`
      passes.
- [x] 1.2 Correct `ECOSYSTEM_PACKAGE_DUCKDB` from `1.5.3` to `2.0.1` in
      `packages/di-effect-core/src/di_effect_core/optional/_catalog/packages.py`. Verify: the same
      registry test passes, and `uv lock --check` reports no change, because the lock already
      resolves `2.0.1`.

## 2. The storage module

- [x] 2.1 Create `packages/di-effect-data/src/di_effect_data/io/storage/ducklake.py` with the module
      docstring boundary, `DuckLakeError`, `attach_ducklake` and `connect_ducklake`, resolving
      `duckdb` through `data_runtime_optional_dependency` and validating arguments with
      `normalize_non_empty_str`; export it from `io/storage/__init__.py`. Verify: a unit test asserts
      an empty `catalog`, `data_path`, `dataset` or `alias` is refused, and that a module without
      `connect` raises `DuckLakeError`.
- [x] 2.2 Implement `list_ducklake_snapshots` and the snapshot record, documented as the catalog's
      history because DuckLake numbers versions per catalog and its `changes` field does not name a
      table for an inlined write. Verify: unit tests over a stub connection assert the executed SQL
      and the mapping of rows to records.
- [x] 2.3 Implement `read_ducklake_dataset` and `write_ducklake_dataset`: one statement per write
      (`INSERT … SELECT` for `append`, `CREATE OR REPLACE TABLE … AS SELECT` for `replace`), Arrow
      out, a registered object or a Parquet path in, and the engine's refusal wrapped in
      `DuckLakeError` without the catalog string. Verify: unit tests over a stub connection assert
      the statement issued for each mode, that `as_of` and `snapshot` together are refused, and that
      an engine error is re-raised as `DuckLakeError` whose message carries neither the catalog nor
      its password.

## 3. Acceptance against a live catalog

- [x] 3.1 Add `tests/integration/di_effect_data/test_ducklake_dataset.py` covering the whole spec in
      one process: a write read back, an earlier snapshot unchanged by a later write, `as_of`
      equal to the same snapshot, an unknown identifier refused with no rows, schema evolution
      leaving an old snapshot readable, and a small dataset readable through the catalog with no
      files. Skipped unless `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` are set.
      Verify: the file passes against a live catalog, and its tests report skipped when the two
      variables are unset.
- [x] 3.2 Add `tests/integration/di_effect_data/test_ducklake_conflict.py`: two child processes
      (`sys.executable -c`) rewrite the same rows and commit; assert exactly one succeeds, one is
      refused, and every row holds the winner's values, with the row and snapshot counts unchanged
      by the refused one. Verify: the file passes against a live catalog and skips without one.

## 4. Documentation and gates

- [x] 4.1 Add a page under `docs/guides/data-platform/` describing the module: the four operations,
      what configuration each needs, and the two behaviours a caller must not discover by accident
      (an unknown snapshot is refused; a small dataset has no files). Register it in that
      directory's README table. Verify: the relative link resolves, and `mise run check` passes,
      including its documentation gate.
- [ ] 4.2 Run `mise run fix`, then `mise run check`, and verify every session passes.
- [ ] 4.3 Run `uv run --frozen openspec validate ducklake-research-dataset --strict` and verify it
      passes.

## Workflow follow-up

- Run the repository's full proof through ETHOS, then land the change by ETHOS's own commands.
- Archive the change after it lands.

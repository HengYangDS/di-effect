# Tasks

## 1. Freeze the archive lake

- [x] 1.1 Delete the archive export module, the DolphinDB archive source and their tests; remove
      the writer lock, staging, quarantine and `hold_dataset` from `layout.py` and
      `write_manifest` from `manifest.py`. Done when the archive package exposes no writer and no
      module imports them.
- [x] 1.2 Make `reconcile_archive` read-only: it reads the manifest and reports each partition's
      finding without rewriting the manifest or moving files. Done when a corrupted file is
      reported in place, the manifest bytes stay equal, and a read-only root reconciles.
- [x] 1.3 Rewrite the archive example to reconciliation only: settings hold the root, one
      `archive_bars_reconcile` pipeline, one Dagster bundle; update the stack and code-location
      tests. Done when the archive tests pass and the Dagster repository lists no archive export.
- [x] 1.4 Write the `archive-lake` delta with the removed, modified and added requirements and
      their acceptance tests. Done when `openspec validate lake-tables-and-archive-freeze --strict`
      and `tests/unit/repository/test_spec_acceptance.py` pass.

## 2. Lake namespaces and one writer per table

- [x] 2.1 Add the closed `namespace` set to `LakeDataset`, a qualified name, the schema argument
      of `table_exists`, and qualified `namespace.table` identifiers in the DuckLake adapter with
      schema creation. Done when dataset and adapter tests pass with the new cases.
- [x] 2.2 Make the exporter and warm-back use the qualified name, create the namespace schema and
      refuse a declaration outside `curated`. Done when the lakehouse unit and DuckLake
      integration tests pass.
- [x] 2.3 Add research partition replacement that requires a `research` declaration and creates
      the dataset when absent. Done when its unit tests pass.

## 3. Raw ODS landing

- [x] 3.1 Add `land_raw_ods` and `lake_raw_manifest`: one transaction replaces the day's partition
      and appends a manifest revision; a repeated fingerprint writes nothing; invalid rows are
      refused; the write discipline applies. Done when unit tests on a recording connection and
      the DuckLake integration tests pass.

## 4. Research factors from the curated lake

- [x] 4.1 Rewrite the research example to read `curated.bars` and `lake_export_manifest`, verify
      each chosen day's lake stamp against the manifest revision, record the source revision and
      fingerprint, and write `research.bar_factors_daily` through the research writer. Done when
      the unit tests pass and the settings hold only the catalog and data path.
- [x] 4.2 Rewrite the factor integration test to export curated bars with the lake exporter and
      cover a new day, an idle run, an unlisted day, a damaged day and two processes. Done when
      the DuckLake session passes.
- [x] 4.3 Write the `research-factors` delta. Done when validation and the spec acceptance test
      pass.

## 5. Lake export example

- [x] 5.1 Add `examples/data_platform/lakehouse` with the curated bars declaration, the daily
      export pipeline and its Dagster projection; join it to the Dagster repository. Done when the
      unit tests and the code-location tests list `lake_bars_export` and its schedule.

## 6. Documentation and remaining delta

- [x] 6.1 Write the `research-lake` delta for namespaces, one writer, raw ODS landing and the
      write discipline. Done when validation and the spec acceptance test pass.
- [x] 6.2 Register the lakehouse example in the catalog and the examples index, and update the
      example READMEs. Done when the examples index and smoke tests pass.
- [x] 6.3 Rewrite the archive lake and DuckLake research zone guides and the blueprint row to the
      frozen archive, the curated lake factors and the lake export. Done when the claims tests and
      documentation checks pass.

## 7. Verification

- [x] 7.1 Run the unit, repository, example, service and DuckLake integration tests, and the lint,
      import, dependency and format checks. Done when every session passes.
- [x] 7.2 Have the whole change reviewed independently. Done when each finding is answered in code
      or in the design.

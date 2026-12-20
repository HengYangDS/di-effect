# Tasks

## 1. The bridge decision record

- [x] 1.1 Write DR-0063 in the record form. Done when
      `docs/decisions/dr-0063-ducklake-bridge-arrow-through-duckdb.md` carries
      `decision_id: DR-0063`, `decision_status: accepted`, `date: 2026-12-20`,
      `relations.current_owner: ../../openspec/specs/data-platform/spec.md`,
      `relations.updates: [DR-0061, DR-0062]`, and the five sections Context; Decision;
      Alternatives Rejected; Consequences and Boundary; Evidence and Revisit in that order, naming
      the Change `lake-export-warmback` in inline code.
- [x] 1.2 Mark DR-0061 and DR-0062 as updated in part. Done when DR-0061 carries
      `updated_by: [DR-0062, DR-0063]` and its bridge sentence ends with an "(Added to by
      DR-0063.)" mark with its link, DR-0062 carries `updated_by: DR-0063` and the sentence leaving the
      bridge choice to the exporter Change ends with its "(Added to by DR-0063.)" mark with its link.
- [x] 1.3 Record DR-0063 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0061 and DR-0062 rows as updated by DR-0063 and a DR-0063 row as Accepted on 2026-12-20.
- [x] 1.4 Record the owner's corrected scope of the ClickHouse question. Done when
      `docs/decisions/dr-0064-clickhouse-primary-warehouse-candidate.md` carries
      `decision_id: DR-0064`, `decision_status: accepted`, `date: 2026-12-20`,
      `relations.current_owner: ../../openspec/specs/data-platform/spec.md` and
      `relations.updates: DR-0061`, and the five sections Context; Decision; Alternatives
      Rejected; Consequences and Boundary; Evidence and Revisit in that order; DR-0061 carries
      `updated_by: [DR-0062, DR-0063, DR-0064]` with "(Replaced by DR-0064.)" mark with its link on its
      replaced scope sentences; `docs/decisions/README.md` shows the DR-0061 row as updated by
      DR-0064 and a DR-0064 row as Accepted on 2026-12-20.

## 2. Lake declaration and stamp

- [x] 2.1 Declare an exported lake table. Done when `io/storage/lakehouse/dataset.py` holds
      `LakeError`, `LakeColumn`, `LakeDataset` and `PartitionStamp`, validates every kind,
      precision, scale, unit, order, watermark and time zone, and renders DuckDB types.
- [x] 2.2 Render the lake encoding in DuckDB. Done when `io/storage/lakehouse/encoding.py` holds
      the value and row SQL, `duckdb_converted_sql`, the order-key check and `duckdb_stamp`, and
      the unit tests match an independent Python reference over every kind and refusal.

## 3. Export

- [x] 3.1 Implement the export transaction. Done when `io/storage/lakehouse/export.py` holds
      `LakeSource`, `LakeExport`, `apply_write_discipline` and `export_lake`, which create the
      manifest and dataset tables, set the partitioning once, convert the pulled rows, check the
      order key, stamp before and after the insert, append revisions and refuse changed or removed
      rows, all in one `run_ducklake_transaction` per day.
- [x] 3.2 Prove the write discipline in the default environment. Done when the unit tests with a
      real DuckDB connection show only append and create statements, the two catalog options, the
      partition expression, the manifest rows committed with the data, a no-op repeat, an
      appended revision, a refused changed row and a refused duplicate order.
- [x] 3.3 Prove the export against a real DuckLake catalog. Done when
      `tests/integration/di_effect_data/test_ducklake_lakehouse.py` is listed in `DUCKLAKE_TESTS`
      in `noxfile.py` and `nox -s ducklake` passes: the snapshot holding the data also reads the
      manifest row, and the catalog options and partitioning hold.

## 4. DolphinDB source and holder

- [x] 4.1 Add the DolphinDB lake source. Done when `DolphinDbLakeSource` in
      `io/connectors/database/dolphindb/lakehouse.py` describes the engine, lists closed days,
      checks the table's column types against the declaration and fetches a day with the declared
      Arrow schema; unit tests cover it with a recording client.
- [x] 4.2 Add the DolphinDB warm-back target. Done when `DolphinDbWarmBackTarget` converts
      timestamps to exchange-local naive, formats decimals as strings, uploads with
      `run_dolphindb_inline`, casts decimals with `decimal128(s, scale)` before deleting and
      appending the day, reads the day back and keeps its mark ledger; unit tests cover the script
      and conversions with a recording client.
- [x] 4.3 Prove the round trip against the stack's DolphinDB. Done when
      `tests/services/heavy/test_lakehouse_export.py` exports closed days into DuckLake, appends a
      revision, refuses a changed row, warms a day back to a DolphinDB table and verifies the
      round-trip stamp, and `nox -s services -- tests/services/heavy` passes on the host.

## 5. ClickHouse holder

- [x] 5.1 Add the ClickHouse warm-back target. Done when `ClickHouseWarmBackTarget` in
      `io/connectors/database/clickhouse/lakehouse.py` ensures its ledger, reads the recorded mark,
      replaces a day (serialize the Arrow stream, delete with `mutations_sync = 2`, then
      ArrowStream insert), reads the day back and records the stamp; unit tests with a recording
      HTTP request cover every query, the basic authentication header, an unbuilt stream and the
      error path.

## 6. Warm-back

- [x] 6.1 Implement warm-back. Done when `io/storage/lakehouse/warmback.py` holds `WarmBackTarget`,
      `WarmBack` and `warm_back`: it reads the manifest at the pinned snapshot, skips a partition
      whose recorded high-water mark and fingerprint equal the manifest's, loads the rest,
      verifies the read-back stamp against the manifest and records the stamp only after
      verification.
- [x] 6.2 Prove warm-back in the two environments. Done when unit tests cover skipping, loading,
      refusing a mismatched read-back and a crash before the mark, and the `ducklake` integration
      test warms a day back from a pinned snapshot and skips it on the second run.

## 7. Checks

- [x] 7.1 Run the repository checks. Done when `ethos lane format --check`, the lint, type and
      import-contract sessions and `openspec validate --all --strict --json` pass on the Change.

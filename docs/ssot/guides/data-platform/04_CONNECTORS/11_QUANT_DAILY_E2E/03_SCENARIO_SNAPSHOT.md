# Scenario Snapshot

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

- Source: MySQL daily snapshots with overwrite writes (`REPLACE INTO`).

- CDC: snapshot diff produces create/update events with stable sequence.

- Binlog CDC (optional): `source.type=binlog` + `register_binlog_io` supports JSONL binlog ingestion
  with per-table `source.pk`.

- PIT: zipper table in DolphinDB (ODS) preserves point-in-time history with
  `valid_from_ts`/`valid_to_ts` as-of filters.

- Compute: DolphinDB `.dos` script calculates cross-sectional factor.

- Sink: factor results dumped to CSV, plus checkpoint + watermark artifacts.

- Fallback: when DolphinDB is disabled, factor is computed in Python and exported.

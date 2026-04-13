# Data Platform - Binlog CDC to PIT PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [PIT and CDC](../pit-cdc.md)
- **Back**: [PIT and CDC](../pit-cdc.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Binlog CDC to PIT)](#poc-dsl-binlog-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Show Stage 1 CDC via binlog-style events feeding a PIT zipper output.

This PoC simulates MySQL row-based binlog events (write/update/delete) as JSONL records. The binlog
reader maps each row event into CDC events, routes events per table, fans out into per-table PIT
zipper outputs (daily bars + fundamentals), writes per-table checkpoint files for resume/replay,
emits a stream checkpoint (binlog cursor), and emits CDC lag/ops metrics for validation.

______________________________________________________________________

## Capability Statement

- `source.type = binlog` + `source.format = binlog-jsonl` demonstrates binlog CDC ingestion.
- `source.pk` is required and supports a per-table mapping (`daily_bars`/`fundamentals`) for primary
  keys.
- Binlog row events are mapped to CDC ops (`c/u/d`) with `source_ts` and `source_seq`.
- Binlog `binlog_file` + `log_pos` are normalized into a monotonic `source_seq`.
- PIT merge produces zipper tables (`daily_bars_zipper`, `fundamentals_zipper`) with
  `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted per table for audit and replay (includes last binlog file/pos).
- Stream checkpoint captures the last binlog cursor across all tables.
- CDC metrics (`cdc_metrics.json`) capture op counts, lag seconds, table counts, and binlog file
  counts.
- Built-in IO registration: `register_binlog_io(io_manager)` in
  `di_effect_dataeng.io_connectors.registry`.

______________________________________________________________________

## PoC DSL (Binlog CDC to PIT)

File: [`examples/cdc_and_pit/binlog_realtime.py`](../../../../examples/cdc_and_pit/binlog_realtime.py)

```python
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step
from di_effect_dataeng.io_connectors.registry import register_binlog_io

extract = extract_step(
    name="extract_binlog",
    source={
        "source.type": "binlog",
        "source.path": "var/data/examples/binlog.jsonl",
        "source.format": "binlog-jsonl",
        "source.pk": {"daily_bars": "bar_id", "fundamentals": "report_id"},
    },
    outputs=("cdc_events",),
    metadata={
        "checkpoint.key": "a_share_daily_bars:binlog",
        "checkpoint.store.type": "file",
        "checkpoint.store.uri": "var/data/examples/cdc_checkpoint.json",
    },
)


@step(name="merge_daily_bars_zipper", inputs=("cdc_events",), outputs=("bars_merge",))
def merge_daily_bars_zipper(events): ...


spec = (
    pipeline("a_share_binlog_cdc_pit")
    .steps(
        extract,
        route_events,
        merge_daily_bars_zipper,
        merge_fundamentals_zipper,
        select_metrics,
        select_stream_checkpoint,
        ...,
    )
    .build()
)
```

Optional binlog params (via `source.params`):

- `binlog.ingest_lag_s`: integer lag applied when `ingest_ts` is missing (default: `1`).
- `binlog.seq_multiplier`: override binlog sequence multiplier (default: `1_000_000`).

______________________________________________________________________

## PoC ETL Run (Minimal)

Run:

Canonical example runner: [RUN-80](../../reference/runbook-registry.md) with module
`examples.cdc_and_pit.binlog_realtime`.

```text
RUN-80 examples.cdc_and_pit.binlog_realtime
```

______________________________________________________________________

## Execution Notes

- The JSONL payload mirrors MySQL row-based binlog events (`write_rows`, `update_rows`,
  `delete_rows`).
- Each row event is mapped to CDC `op` values (`c/u/d`) with a deterministic ordering.
- Binlog rotation is simulated by switching `binlog_file` values to validate ordering across files.
- A routing step splits CDC events by table before each table-specific merge.
- Daily bars + fundamentals are merged into separate zipper tables with the same PIT rules.
- Metrics are written to `cdc_metrics.json` to verify lag/op counts and table/binlog distribution.
- Stream checkpoint (`cdc_checkpoint_stream.json`) captures the resume cursor for the binlog stream.
- Checkpoint consistency is validated: stream cursor >= each table cursor and equals the max table
  cursor for this batch.

______________________________________________________________________

## Evidence Bundle

- Example file: [`examples/cdc_and_pit/binlog_realtime.py`](../../../../examples/cdc_and_pit/binlog_realtime.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_binlog_cdc_pit_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)

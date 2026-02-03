# Data Platform - Binlog CDC to PIT PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Binlog CDC to PIT)](#poc-dsl-binlog-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Show Stage 1 CDC via binlog-style events feeding a PIT zipper output.

This PoC simulates MySQL row-based binlog events (write/update/delete) as JSONL
records. The binlog reader maps each row event into CDC events, routes events
per table, fans out into per-table PIT zipper outputs (orders + customers),
writes per-table checkpoint files for resume/replay, emits a stream checkpoint
(binlog cursor), and emits CDC lag/ops metrics for validation.

## Capability Statement

- `source.type = binlog` + `source.format = binlog-jsonl` demonstrates binlog CDC ingestion.
- `source.pk` supports a per-table mapping (`orders`/`customers`) for primary keys.
- Binlog row events are mapped to CDC ops (`c/u/d`) with `source_ts` and `source_seq`.
- Binlog `binlog_file` + `log_pos` are normalized into a monotonic `source_seq`.
- PIT merge produces zipper tables (`orders_zipper`, `customers_zipper`) with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted per table for audit and replay (includes last binlog file/pos).
- Stream checkpoint captures the last binlog cursor across all tables.
- CDC metrics (`cdc_metrics.json`) capture op counts, lag seconds, table counts, and binlog file counts.

## PoC DSL (Binlog CDC to PIT)

File: `examples/data_platform/binlog_cdc_pit_poc.py`

```python
from di_effect_data.pipeline import extract_step, load_step, pipeline, step

extract = extract_step(
    name='extract_binlog',
    source={
        'type': 'binlog',
        'path': '/tmp/binlog.jsonl',
        'format': 'binlog-jsonl',
        'pk': {'orders': 'order_id', 'customers': 'customer_id'},
    },
    outputs=('cdc_events',),
    metadata={
        'checkpoint.key': 'orders:binlog',
        'checkpoint.store.type': 'file',
        'checkpoint.store.uri': '/tmp/cdc_checkpoint.json',
    },
)

@step(name='merge_orders_zipper', inputs=('cdc_events',), outputs=('orders_merge',))
def merge_orders_zipper(events):
    ...

spec = (
    pipeline('orders_binlog_cdc_pit')
    .steps(extract, route_events, merge_orders_zipper, merge_customers_zipper, select_metrics, select_stream_checkpoint, ...)
    .edges(
        ('extract_binlog', 'select_metrics'),
        ('extract_binlog', 'select_stream_checkpoint'),
        ('extract_binlog', 'route_events'),
        ('route_events', 'merge_orders_zipper'),
        ('route_events', 'merge_customers_zipper'),
        ('merge_orders_zipper', 'select_orders_zipper'),
        ('select_orders_zipper', 'load_orders_zipper'),
        ('merge_customers_zipper', 'select_customers_zipper'),
        ('select_customers_zipper', 'load_customers_zipper'),
        ('select_stream_checkpoint', 'load_stream_checkpoint'),
    )
    .build()
)
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.binlog_cdc_pit_poc
```

## Execution Notes

- The JSONL payload mirrors MySQL row-based binlog events (`write_rows`, `update_rows`, `delete_rows`).
- Each row event is mapped to CDC `op` values (`c/u/d`) with a deterministic ordering.
- Binlog rotation is simulated by switching `binlog_file` values to validate ordering across files.
- A routing step splits CDC events by table before each table-specific merge.
- Orders + customers are merged into separate zipper tables with the same PIT rules.
- Metrics are written to `cdc_metrics.json` to verify lag/op counts and table/binlog distribution.
- Stream checkpoint (`cdc_checkpoint_stream.json`) captures the resume cursor for the binlog stream.
- Checkpoint consistency is validated: stream cursor >= each table cursor and equals the max table cursor for this batch.

## Evidence Bundle

- Example file: `examples/data_platform/binlog_cdc_pit_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_binlog_cdc_pit_example`

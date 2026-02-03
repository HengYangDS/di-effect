# Data Platform - Multi-source PIT PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Multi-source to PIT)](#poc-dsl-multi-source-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Show Stage 1 multi-source fusion (RDBMS + CSV) feeding CDC/PIT zipper output.

This PoC demonstrates two upstream sources (RDBMS + CSV) normalized into a
CDC event stream, merged into a PIT zipper table written to DolphinDB
(`sink.type = dolphindb`). Checkpoint and reconciliation metrics are emitted
as file sinks alongside the zipper output.

## Capability Statement

- `source.type = rdbms` + `source.type = file` demonstrate multi-source ingestion.
- Normalization merges rows into CDC events with `source_ts`, `source_seq`, and `ingest_ts`.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- Reconciliation metrics capture overlap keys and latest-source dominance.

## PoC DSL (Multi-source to PIT)

File: `examples/data_platform/multi_source_pit_poc.py`

```python
from di_effect_data.pipeline import extract_step, load_step, pipeline, step

extract_rdbms = extract_step(
    name='extract_rdbms',
    source={
        'type': 'rdbms',
        'table': 'orders',
        'params': {'database': '/tmp/orders.db'},
    },
    outputs=('orders_rdbms',),
    metadata={'sql.path': '/tmp/orders.sql', 'sql.dialect': 'mysql'},
)

extract_csv = extract_step(
    name='extract_csv',
    source={'type': 'file', 'path': '/tmp/orders.csv', 'format': 'csv'},
    outputs=('orders_csv',),
)

@step(name='normalize_events', inputs=('orders_rdbms', 'orders_csv'), outputs=('cdc_payload',))
def normalize_events(rdbms_rows, csv_rows):
    ...

spec = (
    pipeline('orders_multi_source_pit')
    .steps(extract_rdbms, extract_csv, normalize_events, ...)
    .edges(
        ('extract_rdbms', 'normalize_events'),
        ('extract_csv', 'normalize_events'),
        ('merge_zipper', 'select_zipper'),
        ('select_zipper', 'load_zipper'),
    )
    .build()
)
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.multi_source_pit_poc
```

## Execution Notes

- SQLite is used as a stand-in for MySQL in the PoC.
- CDC normalization is handled by `di_effect_data.fusion.build_multi_source_cdc_payload`.
- PIT merge + checkpointing uses `di_effect_data.cdc.merge_cdc_events` and `di_effect_data.cdc.build_checkpoint`.
- Metrics are stored in `cdc_metrics.json` to prove multi-source overlap handling.

## Evidence Bundle

- Example file: `examples/data_platform/multi_source_pit_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_multi_source_pit_example`

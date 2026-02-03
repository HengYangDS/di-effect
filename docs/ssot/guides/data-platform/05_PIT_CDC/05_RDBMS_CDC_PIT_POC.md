# Data Platform - RDBMS CDC to PIT PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS CDC to PIT)](#poc-dsl-rdbms-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Show Stage 1 CDC + PIT behavior with a MySQL-style RDBMS source and a DolphinDB PIT sink.

This PoC demonstrates a CDC event stream extracted from an RDBMS
(`source.type = rdbms`) merged into a PIT zipper table written to DolphinDB
(`sink.type = dolphindb`). A checkpoint file is written alongside the PIT sink.

## Capability Statement

- `source.type = rdbms` + `source.table` + `sql.path` describe CDC extraction (MySQL-style).
- `checkpoint.*` metadata captures resume state for CDC.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- CDC + PIT are Stage 1 deliverables (see [00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md#execution-roadmap-quant-platform-batch-first-pit-required)).

## PoC DSL (RDBMS CDC to PIT)

File: `examples/data_platform/cdc_pit_poc.py`

```python
from di_effect_data.pipeline import extract_step, load_step, pipeline, step

extract = extract_step(
    name='extract_cdc',
    source={
        'type': 'rdbms',
        'table': 'cdc_events',
        'params': {'database': '/tmp/cdc.db'},
    },
    outputs=('orders_cdc',),
    metadata={
        'sql.path': '/tmp/cdc_events.sql',
        'sql.dialect': 'mysql',
        'checkpoint.key': 'orders:cdc',
        'checkpoint.store.type': 'file',
        'checkpoint.store.uri': '/tmp/cdc_checkpoint.json',
    },
)

@step(name='merge_zipper', inputs=('orders_cdc',), outputs=('merge_output',))
def merge_zipper(events):
    ...

spec = (
    pipeline('orders_cdc_pit')
    .steps(extract, merge_zipper, ...)
    .edges(
        ('extract_cdc', 'merge_zipper'),
        ('merge_zipper', 'select_zipper'),
        ('merge_zipper', 'select_checkpoint'),
        ('select_zipper', 'load_zipper'),
        ('select_checkpoint', 'load_checkpoint'),
    )
    .build()
)
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.cdc_pit_poc
```

## Execution Notes

- SQLite is used as a stand-in for MySQL in the PoC.
- CDC event ordering is `(pk, source_ts, source_seq)` to keep merges deterministic.
- PIT zipper rows track `valid_from_ts`/`valid_to_ts` with `is_current` for as-of queries.

## Evidence Bundle

- Example file: `examples/data_platform/cdc_pit_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_cdc_pit_poc_example`

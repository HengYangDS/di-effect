# Data Platform - RDBMS CDC to PIT PoC

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS CDC to PIT)](#poc-dsl-rdbms-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Show Stage 1 CDC + PIT behavior for A-share daily bars with a MySQL-style RDBMS source and a DolphinDB PIT sink.

This PoC demonstrates a CDC event stream extracted from an RDBMS
(`source.type = rdbms`) merged into a PIT zipper table written to DolphinDB
(`sink.type = dolphindb`). A checkpoint file is written alongside the PIT sink.

______________________________________________________________________

## Capability Statement

- `source.type = rdbms` + `source.table` + `sql.path` describe CDC extraction (MySQL-style).
- `checkpoint.*` metadata captures resume state for CDC.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- CDC + PIT are Stage 1 deliverables (see [00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md#execution-roadmap---quant-platform-batch-first-pit-required)).

______________________________________________________________________

## PoC DSL (RDBMS CDC to PIT)

File: `examples/cdc_and_pit/cdc_to_pit.py`

```python
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

extract = extract_step(
    name='extract_cdc',
    source=rdbms_source(table='cdc_events', database='/tmp/cdc.db'),
    outputs=('bars_cdc',),
    metadata={
        'sql.path': '/tmp/cdc_events.sql',
        'sql.dialect': 'mysql',
        'checkpoint.key': 'a_share_daily_bars:cdc',
        'checkpoint.store.type': 'file',
        'checkpoint.store.uri': '/tmp/cdc_checkpoint.json',
    },
)

@step(name='merge_zipper', inputs=('bars_cdc',), outputs=('merge_output',))
def merge_zipper(events):
    ...

spec = (
    pipeline('a_share_daily_cdc_pit')
    .steps(extract, merge_zipper, ...)
    .build()
)
```

______________________________________________________________________

## PoC ETL Run (Minimal)

Run:

```text
RUN-80 examples.cdc_and_pit.cdc_to_pit
```

______________________________________________________________________

## Execution Notes

- SQLite is used as a stand-in for MySQL in the PoC.
- CDC event ordering is `(pk, source_ts, source_seq)` to keep merges deterministic.
- PIT zipper rows track `valid_from_ts`/`valid_to_ts` with `is_current` for as-of queries.

______________________________________________________________________

## Evidence Bundle

- Example file: `examples/cdc_and_pit/cdc_to_pit.py`
- Smoke test: `tests/integration/data_platform/test_data_platform_examples.py::test_cdc_pit_poc_example`

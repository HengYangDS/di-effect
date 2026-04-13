# Data Platform - RDBMS CDC to PIT PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [PIT and CDC](../pit-cdc.md)
- **Back**: [PIT and CDC](../pit-cdc.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (RDBMS CDC to PIT)](#poc-dsl-rdbms-cdc-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Show Stage 1 CDC + PIT behavior for A-share daily bars with a MySQL-style RDBMS source
> and a DolphinDB PIT sink.

This PoC demonstrates a CDC event stream extracted from an RDBMS (`source.type = rdbms`) merged into
a PIT zipper table written to DolphinDB (`sink.type = dolphindb`). A checkpoint file is written
alongside the PIT sink.

______________________________________________________________________

## Capability Statement

- `source.type = rdbms` + `source.table` + `resource.uri` describe CDC extraction (MySQL-style).
- `checkpoint.*` metadata captures resume state for CDC.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- CDC + PIT are Stage 1 deliverables (see
  [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)](../README.md#data-platform---overview)).

______________________________________________________________________

## PoC DSL (RDBMS CDC to PIT)

File: [`examples/cdc_and_pit/cdc_to_pit.py`](../../../../examples/cdc_and_pit/cdc_to_pit.py)

```python
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

extract = extract_step(
    name="extract_cdc",
    source=rdbms_source(table="cdc_events", database="var/data/examples/cdc.db"),
    outputs=("bars_cdc",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/market/cdc_events@v1",
        SQL_DIALECT: "mysql",
        SQL_PARAMS: {
            "start_ts": "2026-01-02T00:00:00",
            "end_ts": "2026-01-03T00:00:00",
        },
        "checkpoint.key": "a_share_daily_bars:cdc",
        "checkpoint.store.type": "file",
        "checkpoint.store.uri": "var/data/examples/cdc_checkpoint.json",
    },
)


@step(name="merge_zipper", inputs=("bars_cdc",), outputs=("merge_output",))
def merge_zipper(events): ...


spec = pipeline("a_share_daily_cdc_pit").steps(extract, merge_zipper, ...).build()
```

______________________________________________________________________

## PoC ETL Run (Minimal)

Run:

Canonical example runner: [RUN-80](../../reference/runbook-registry.md) with module
`examples.cdc_and_pit.cdc_to_pit`.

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

- Example file: [`examples/cdc_and_pit/cdc_to_pit.py`](../../../../examples/cdc_and_pit/cdc_to_pit.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_cdc_pit_poc_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)

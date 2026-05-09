# Data Platform - Multi-source PIT PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [PIT and CDC](../pit-cdc.md)
- **Back**: [PIT and CDC](../pit-cdc.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Multi-source to PIT)](#poc-dsl-multi-source-to-pit)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

---

## Purpose

> **Goal**: Show Stage 1 multi-source fusion (RDBMS + CSV) feeding CDC/PIT zipper output for A-share
> daily bars.

This PoC demonstrates two upstream sources (RDBMS + CSV) normalized into a CDC event stream, merged
into a PIT zipper table written to DolphinDB (`sink.type = dolphindb`). Checkpoint and
reconciliation metrics are emitted as file sinks alongside the zipper output.

---

## Capability Statement

- `source.type = rdbms` + `source.type = file` demonstrate multi-source ingestion.
- Normalization merges rows into CDC events with `source_ts`, `source_seq`, and `ingest_ts`.
- PIT merge produces a zipper table with `valid_from_ts`, `valid_to_ts`, and `is_current`.
- Checkpoint output is emitted as a file sink for audit and replay.
- Reconciliation metrics capture overlap keys and latest-source dominance.

---

## PoC DSL (Multi-source to PIT)

File: [`examples/data_fusion/multi_source_pit.py`][ref-1]

```python
from di_effect_data.io.spec.file import file_source
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_data.pipeline.dsl.steps import extract_step, load_step, pipeline, step

extract_rdbms = extract_step(
    name="extract_rdbms",
    source=rdbms_source(
        table="daily_bars", database="var/data/examples/a_share_daily_bars.db"
    ),
    outputs=("bars_rdbms",),
    metadata={
        "resource.uri": "res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1",
        SQL_DIALECT: "mysql",
    },
)

extract_csv = extract_step(
    name="extract_csv",
    source=file_source(path="var/data/examples/a_share_daily_bars.csv", fmt="csv"),
    outputs=("bars_csv",),
)


@step(
    name="normalize_events", inputs=("bars_rdbms", "bars_csv"), outputs=("cdc_payload",)
)
def normalize_events(rdbms_rows, csv_rows): ...


spec = (
    pipeline("a_share_daily_multi_source_pit")
    .steps(extract_rdbms, extract_csv, normalize_events, ...)
    .build()
)
```

---

## PoC ETL Run (Minimal)

Run:

Canonical example runner: [RUN-21](../../reference/runbook-registry.md).

```bash
di-effect repo workflow data-platform examples
```

---

## Execution Notes

- SQLite is used as a stand-in for MySQL in the PoC.
- CDC normalization is handled by `di_effect_data.cdc.multi_source.build_multi_source_cdc_payload`.
- PIT merge + checkpointing uses `di_effect_data.cdc.merge_cdc_events` and
  `di_effect_data.cdc.build_checkpoint`.
- Metrics are stored in `cdc_metrics.json` to prove multi-source overlap handling.

---

## Evidence Bundle

- Example file: [`examples/data_fusion/multi_source_pit.py`][ref-2]
- Smoke test: `tests/integration/data_platform`
  `test_data_platform_examples.py::test_multi_source_pit_example` ([source][ref-3])

[ref-1]: ../../../../examples/data_fusion/multi_source_pit.py
[ref-2]: ../../../../examples/data_fusion/multi_source_pit.py
[ref-3]: ../../../../tests/integration/data_platform/test_data_platform_examples.py

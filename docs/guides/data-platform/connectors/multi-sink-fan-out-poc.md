# Data Platform - Multi-Sink Fan-Out PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Fan-Out)](#poc-dsl-fan-out)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Prove multi-sink fan-out is supported by the DSL and adapters.

This PoC shows a single transformed dataset being written to multiple sinks by modeling each output
as a dedicated `load_step`.

______________________________________________________________________

## Capability Statement

- Multi-sink output is modeled as **multiple `load_step` nodes** sharing the same upstream dataset.
- Each sink uses its own `sink.*` metadata (type, path, table, mode).
- Fan-out is inferred from shared `inputs/outputs`; explicit edges stay optional for non-IO control
  deps.
- Sink failover is **not** modeled as `sink.candidates` (not defined); use separate sinks or
  adapter-specific behavior if needed.
- Low-code execution uses `IOManager` + `run_pipeline_with_io`.

______________________________________________________________________

## PoC DSL (Fan-Out)

File: [`examples/data_fusion/multi_sink.py`](../../../../examples/data_fusion/multi_sink.py)

```python
from di_effect_data.io_spec.files import file_sink, file_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

source = file_source(path="var/data/examples/raw/orders.csv", fmt="csv")
sink_csv = file_sink(path="var/data/examples/curated/orders.csv", fmt="csv")
sink_json = file_sink(path="var/data/examples/curated/orders.json", fmt="json")


@step(inputs=("orders_raw",), outputs=("orders_curated",))
def transform_orders(rows):
    return [
        {
            "order_id": row["order_id"],
            "amount": row["amount"],
            "amount_taxed": round(row["amount"] * 1.1, 2),
        }
        for row in rows
    ]


builder = pipeline("orders_multi_sink").steps(
    extract_step(name="extract_orders", source=source, outputs=("orders_raw",)),
    transform_orders,
    load_step(name="load_csv", inputs=("orders_curated",), sink=sink_csv),
    load_step(name="load_json", inputs=("orders_curated",), sink=sink_json),
)
spec = builder.build()
```

Expected Mermaid diagram:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Extract["Extract orders"] --> Transform["Transform orders"]
  Transform --> Csv["Load CSV"]
  Transform --> Json["Load JSON"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Extract,Transform,Csv,Json step
```

______________________________________________________________________

## PoC ETL Run (Minimal)

The example runs a real ETL flow with only stdlib IO:

- Read CSV source (`source.*`)
- Transform rows (`transform_orders`)
- Write CSV + JSON sinks (`sink.*`)

Run:

Canonical example runner: [RUN-80](../../reference/runbook-registry.md) with module
`examples.data_fusion.multi_sink`.

```text
RUN-80 examples.data_fusion.multi_sink
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_data.io_spec.files import file_sink, file_source
from di_effect_dataeng.io_connectors.registry import register_file_io

io_manager = IOManager()
register_file_io(io_manager)
source = file_source(path="var/data/examples/raw/orders.csv", fmt="csv")
sink_csv = file_sink(path="var/data/examples/curated/orders.csv", fmt="csv")
sink_json = file_sink(path="var/data/examples/curated/orders.json", fmt="json")
spec = (
    pipeline("orders_multi_sink")
    .steps(
        extract_step(name="extract_orders", source=source, outputs=("orders_raw",)),
        transform_orders,
        load_step(name="load_csv", inputs=("orders_curated",), sink=sink_csv),
        load_step(name="load_json", inputs=("orders_curated",), sink=sink_json),
    )
    .build()
)
run_pipeline_with_io(spec, io_manager)
```

______________________________________________________________________

## Execution Notes

- The DSL proof is structural: adapters resolve `sink.*` metadata per step.
- The PoC runner uses file sinks (csv/json) to keep the example dependency-free.
- In production, adapters resolve the same metadata to real sinks.

______________________________________________________________________

## Evidence Bundle

- Example file: [`examples/data_fusion/multi_sink.py`](../../../../examples/data_fusion/multi_sink.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_multi_sink_example`](../../../../tests/integration/data_platform/test_data_platform_examples.py)
- DSL policy keys: `sink.*` in [Policy DSL - Metadata
  Keys](../appendix.md#policy-dsl---metadata-keys)

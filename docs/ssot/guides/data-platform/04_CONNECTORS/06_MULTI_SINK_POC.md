# Data Platform - Multi-Sink Fan-Out PoC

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
- [PoC DSL (Fan-Out)](#poc-dsl-fan-out)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

______________________________________________________________________

## Purpose

> **Goal**: Prove multi-sink fan-out is supported by the DSL and adapters.

This PoC shows a single transformed dataset being written to multiple sinks
by modeling each output as a dedicated `load_step`.

______________________________________________________________________

## Capability Statement

- Multi-sink output is modeled as **multiple `load_step` nodes** sharing the
  same upstream dataset.
- Each sink uses its own `sink.*` metadata (type, path, table, mode).
- Fan-out is inferred from shared `inputs/outputs`; explicit edges stay optional for non-IO control deps.
- Sink failover is **not** modeled as `sink.candidates` (not defined); use
  separate sinks or adapter-specific behavior if needed.
- Low-code execution uses `IOManager` + `run_pipeline_with_io`.

______________________________________________________________________

## PoC DSL (Fan-Out)

File: `examples/data_fusion/multi_sink.py`

```python
from di_effect_data.io_spec.files import file_sink, file_source
from di_effect_data.pipeline.steps import extract_step, load_step, pipeline, step

source = file_source(path='/data/raw/orders.csv', fmt='csv')
sink_csv = file_sink(path='/data/curated/orders.csv', fmt='csv')
sink_json = file_sink(path='/data/curated/orders.json', fmt='json')

@step(inputs=('orders_raw',), outputs=('orders_curated',))
def transform_orders(rows):
    return [
        {
            'order_id': row['order_id'],
            'amount': row['amount'],
            'amount_taxed': round(row['amount'] * 1.1, 2),
        }
        for row in rows
    ]

builder = pipeline('orders_multi_sink').steps(
    extract_step(name='extract_orders', source=source, outputs=('orders_raw',)),
    transform_orders,
    load_step(name='load_csv', inputs=('orders_curated',), sink=sink_csv),
    load_step(name='load_json', inputs=('orders_curated',), sink=sink_json),
)
spec = builder.build()
```

Expected Mermaid shape:

```text
flowchart TD
  extract_orders --> transform_orders
  transform_orders --> load_csv
  transform_orders --> load_json
```

______________________________________________________________________

## PoC ETL Run (Minimal)

The example runs a real ETL flow with only stdlib IO:

- Read CSV source (`source.*`)
- Transform rows (`transform_orders`)
- Write CSV + JSON sinks (`sink.*`)

Run:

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
source = file_source(path='/data/raw/orders.csv', fmt='csv')
sink_csv = file_sink(path='/data/curated/orders.csv', fmt='csv')
sink_json = file_sink(path='/data/curated/orders.json', fmt='json')
spec = pipeline('orders_multi_sink').steps(
    extract_step(name='extract_orders', source=source, outputs=('orders_raw',)),
    transform_orders,
    load_step(name='load_csv', inputs=('orders_curated',), sink=sink_csv),
    load_step(name='load_json', inputs=('orders_curated',), sink=sink_json),
).build()
run_pipeline_with_io(spec, io_manager)
```

______________________________________________________________________

## Execution Notes

- The DSL proof is structural: adapters resolve `sink.*` metadata per step.
- The PoC runner uses file sinks (csv/json) to keep the example dependency-free.
- In production, adapters resolve the same metadata to real sinks.

______________________________________________________________________

## Evidence Bundle

- Example file: `examples/data_fusion/multi_sink.py`
- Smoke test: `tests/integration/data_platform/test_data_platform_examples.py::test_multi_sink_example`
- DSL policy keys: `sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`

# Data Platform - Redis Snapshot PoC

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Snapshot)](#poc-dsl-snapshot)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

---

## Purpose

> **Goal**: Prove Redis batch snapshots are supported by the DSL + IO connectors.

This PoC shows a Redis key snapshot being extracted and written to a JSON file sink using
`source.type=redis` and `sink.type=file`.

---

## Capability Statement

- Redis snapshots use `source.type=redis` with `source.uri` and optional `source.params` (e.g.,
  `match`, `decode`, `count`).
- Snapshot results are a mapping keyed by Redis keys (type + value).
- The PoC uses the same low-code runner pattern as other IO examples.
- Sink writing is handled by `register_file_io` (`sink.format=json`).

---

## PoC DSL (Snapshot)

File: [`examples/data_ingestion/connectors/redis.py`][ref-1]

```python
from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.redis import redis_source
from di_effect_data.pipeline.dsl.steps import extract_step, load_step, pipeline

source = redis_source("redis://localhost:6379/0", match="orders:*", decode=True)
sink = file_sink(path="var/data/examples/redis_snapshot.json", fmt="json")

spec = (
    pipeline("orders_redis_snapshot")
    .steps(
        extract_step(name="extract_redis", source=source, outputs=("snapshot",)),
        load_step(name="load_snapshot", inputs=("snapshot",), sink=sink),
    )
    .build()
)
```

Expected Mermaid diagram:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Extract["Extract Redis"] --> Load["Load snapshot"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Extract,Load step
```

---

## PoC ETL Run (Minimal)

Run:

```bash
di-effect repo workflow data-platform examples
```

Low-code runner:

```python
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.connectors.registration.cache.redis import (
    register_redis_snapshot_io,
)
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io

io_manager = IOManager()
register_redis_snapshot_io(io_manager)
register_file_io(io_manager)
run_pipeline_with_io(spec, io_manager)
```

---

## Execution Notes

Canonical example runner: [RUN-21](../../reference/runbook-registry.md).

- The example uses a stubbed Redis client to keep the PoC dependency-free.
- `source.uri` is required by policy even when a client is injected.
- Redis-protocol engines (for example, Dragonfly) can be used as drop-in options; keep
  `source.type=redis` and `source.uri` in the `redis://` scheme for portability.
- Snapshot decoding is controlled by `source.params.decode`.

---

## Evidence Bundle

- Example file: [`examples/data_ingestion/connectors/redis.py`][ref-2]
- Smoke test: `tests/integration/data_platform`
  `test_data_platform_examples.py::test_redis_snapshot_example` ([source][ref-3])
- DSL policy keys: `source.*`/`sink.*` in
  [Policy DSL - Metadata Keys](../appendix.md#policy-dsl---metadata-keys)

[ref-1]: ../../../../examples/data_ingestion/connectors/redis.py
[ref-2]: ../../../../examples/data_ingestion/connectors/redis.py
[ref-3]: ../../../../tests/integration/data_platform/test_data_platform_examples.py

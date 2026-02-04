# Data Platform - Redis Snapshot PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Snapshot)](#poc-dsl-snapshot)
- [PoC ETL Run (Minimal)](#poc-etl-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Prove Redis batch snapshots are supported by the DSL + IO connectors.

This PoC shows a Redis key snapshot being extracted and written to a JSON
file sink using `source.type=redis` and `sink.type=file`.

## Capability Statement

- Redis snapshots use `source.type=redis` with `source.uri` and optional
  `source.params` (e.g., `match`, `decode`, `count`).
- Snapshot results are a mapping keyed by Redis keys (type + value).
- The PoC uses the same low-code runner pattern as other IO examples.
- Sink writing is handled by `register_file_io` (`sink.format=json`).

## PoC DSL (Snapshot)

File: `examples/data_platform/redis_snapshot_poc.py`

```python
from di_effect_data.pipeline import extract_step, load_step, pipeline

source = {
    'type': 'redis',
    'uri': 'redis://localhost:6379/0',
    'params': {'match': 'orders:*', 'decode': True},
}
sink = {
    'type': 'file',
    'path': '/data/redis_snapshot.json',
    'format': 'json',
}

spec = pipeline('orders_redis_snapshot').steps(
    extract_step(name='extract_redis', source=source, outputs=('snapshot',)),
    load_step(name='load_snapshot', inputs=('snapshot',), sink=sink),
).build()
```

Expected Mermaid shape:

```text
flowchart TD
  extract_redis --> load_snapshot
```

## PoC ETL Run (Minimal)

Run:

```text
python -m examples.data_platform.redis_snapshot_poc
```

Low-code runner:

```python
from di_effect_data.io_runtime import IOManager, run_pipeline_with_io
from di_effect_dataeng.io_connectors import register_file_io, register_redis_snapshot_io

io_manager = IOManager()
register_redis_snapshot_io(io_manager)
register_file_io(io_manager)
run_pipeline_with_io(spec, io_manager)
```

## Execution Notes

- The example uses a stubbed Redis client to keep the PoC dependency-free.
- `source.uri` is required by policy even when a client is injected.
- Snapshot decoding is controlled by `source.params.decode`.

## Evidence Bundle

- Example file: `examples/data_platform/redis_snapshot_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_redis_snapshot_example`
- DSL policy keys: `source.*`/`sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`

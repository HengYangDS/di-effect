# Data Platform - Memmap IO PoC

Part of the Data Platform guide. Index: [../README.md](../README.md)<br>
Section Index: [README.md](README.md)<br>
Back: [../../README.md](../../README.md)<br>
Spec/Plan/Runner: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Purpose](#purpose)
- [Capability Statement](#capability-statement)
- [PoC DSL (Memmap IO)](#poc-dsl-memmap-io)
- [PoC Run (Minimal)](#poc-run-minimal)
- [Execution Notes](#execution-notes)
- [Evidence Bundle](#evidence-bundle)

## Purpose

> **Goal**: Show that NumPy memmap can be used as a source and sink via metadata.

This PoC proves low-code ETL from a memmap-backed dataset, using the same
DSL and IO runtime as other connectors.

## Capability Statement

- Memmap is expressed as `source.type=memmap` and `sink.type=memmap`.
- Required metadata: `memmap.dtype` + `memmap.shape`, plus `source.path` or `sink.path`.
- IO integration is provided via `di_effect_data.memmap.register_memmap_io`.
- The DSL stays unchanged; only metadata and IO handlers vary.

## PoC DSL (Memmap IO)

File: `examples/data_platform/memmap_poc.py`

```python
from di_effect_data.memmap import memmap_source_step, memmap_sink_step
from di_effect_data.pipeline import pipeline, step

@step(inputs=('raw',), outputs=('scaled',))
def scale_array(data):
    return data * 2.0

extract = memmap_source_step(
    name='extract_memmap',
    path='/tmp/input.dat',
    dtype='float32',
    shape=(4, 3),
    outputs=('raw',),
)
load = memmap_sink_step(
    name='load_memmap',
    path='/tmp/output.dat',
    dtype='float32',
    shape=(4, 3),
    inputs=('scaled',),
)

spec = pipeline('memmap_etl').steps(extract, scale_array, load).build()
```

Expected Mermaid shape:

```text
flowchart TD
  extract_memmap --> scale_array
  scale_array --> load_memmap
```

## PoC Run (Minimal)

Run:

```text
python -m examples.data_platform.memmap_poc
```

The PoC uses:

- `di_effect_data.memmap.register_memmap_io` to bind handlers to `IOManager`.
- `memmap.*` metadata to describe dtype, shape, and open mode.
- A low-code runner (`run_pipeline_with_io`) to execute the pipeline.

## Execution Notes

- This example requires NumPy; the PoC exits early if NumPy is unavailable.
- Memmap is file-backed; do not resize the array after creation.
- For large datasets, keep transformations streaming or chunked.

## Evidence Bundle

- Example file: `examples/data_platform/memmap_poc.py`
- Smoke test: `tests/integration/test_examples_smoke.py::test_memmap_poc_example`
- DSL policy keys: `memmap.*`, `source.*`, `sink.*` in `docs/ssot/guides/data-platform/90_APPENDIX.md`
- Local run evidence: `var/evidence/data-platform-examples-2026-02-03.txt`

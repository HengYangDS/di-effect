# Hot Path Examples

`hot_path/` owns the canonical event-driven and reconcile pipeline specs shared by orchestration
projections. It is a current LTS example of the compile-before-projection boundary for hot-path
plans, not a provider runtime activation surface. The public module is a spec source: it exposes
`build_*_spec(...)` functions and does not define `main()`.

## Public Example

| File                         | Current role                                      |
| ---------------------------- | ------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | Hot-path L1 skeleton and nightly reconcile specs. |

Private `_airflow/`, `_orchestration.py`, and `_projections.py` hold projection support for the
public pipeline.

---

## Current LTS Lowering

Hot-path specs compile before Airflow and Dagster projection bundles are built:

```text
PipelineSpec -> CompiledOrchestrationSource -> OrchestrationProjectionBundle
```

The compiled-source helpers call `compile_orchestration_source(...)`; projection helpers consume
that compiled source. The resulting bundles prove adapter payload shape and remain downstream of
provider execution.

---

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_hot_path_pipelines.py \
  tests/unit/examples/test_data_platform_orchestration_helpers.py
```

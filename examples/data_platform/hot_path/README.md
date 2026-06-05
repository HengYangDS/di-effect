# Hot Path Examples

`hot_path/` owns the canonical event-driven and reconcile pipeline specs shared by orchestration
projections.

## Public Example

| File                         | Focus                                             |
| ---------------------------- | ------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | Hot-path L1 skeleton and nightly reconcile specs. |

Private `_airflow/`, `_orchestration.py`, and `_projections.py` hold projection support for the
public pipeline.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.hot_path.pipeline
```

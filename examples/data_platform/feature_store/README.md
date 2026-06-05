# Feature Store Examples

`feature_store/` owns the data-platform feature-store reference example.
The public module is a payload runner: `main()` returns `dict[str, object]`.

## Public Example

| File                                             | Focus                                                                                                 |
| ------------------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| [`reference_pipeline.py`](reference_pipeline.py) | Feature computation, training-set assembly, quality checks, online publishing, and lineage snapshots. |

Private `model/`, `runtime/`, and `workflow/` directories hold implementation support for the public
reference pipeline.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.feature_store.reference_pipeline
```

# Observability Examples

`observability/` owns data-platform examples for monitoring and health snapshots. Public modules in
this leaf are payload runners: `main()` returns `dict[str, object]`.

## Public Examples

| File                                               | Focus                                                           |
| -------------------------------------------------- | --------------------------------------------------------------- |
| [`pipeline_monitoring.py`](pipeline_monitoring.py) | CDC metrics, watermarks, checkpoints, and monitoring snapshots. |
| [`hot_path_health.py`](hot_path_health.py)         | Hot-path SLA health metadata on data-map snapshots.             |

Private `_...` directories hold implementation support for those public modules.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.observability.pipeline_monitoring
di-effect repo workflow examples --example examples.data_platform.observability.hot_path_health
```

## Related Subjects

- [`../governance/`](../governance/): quality, lineage, and compliance examples.
- [`../hot_path/`](../hot_path/): hot-path specs consumed by health checks.

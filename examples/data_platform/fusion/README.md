# Data Fusion Examples

`fusion/` owns examples for combining data across sources and sinks. Public modules in this leaf are
payload runners: `main()` returns `dict[str, object]`.

## Public Examples

| File                                               | Focus                                                 |
| -------------------------------------------------- | ----------------------------------------------------- |
| [`multi_source_fusion.py`](multi_source_fusion.py) | Merge rows from multiple source systems.              |
| [`multi_source_pit.py`](multi_source_pit.py)       | Align multi-source data with point-in-time semantics. |
| [`multi_sink.py`](multi_sink.py)                   | Fan out writes to multiple destinations.              |

Private `_...` directories hold implementation support for those public modules.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.fusion.multi_source_fusion
di-effect repo workflow examples --example examples.data_platform.fusion.multi_source_pit
di-effect repo workflow examples --example examples.data_platform.fusion.multi_sink
```

## Related Subjects

- [`../ingestion/`](../ingestion/): connector examples used by fusion workflows.
- [`../cdc_pit/`](../cdc_pit/): point-in-time semantics used by fusion workflows.

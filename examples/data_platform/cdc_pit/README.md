# CDC/PIT Examples

`cdc_pit/` owns data-platform examples for Change Data Capture and point-in-time state. Public
modules in this leaf are payload runners: `main()` returns `dict[str, object]`.

## Public Examples

| File                                       | Focus                                                            |
| ------------------------------------------ | ---------------------------------------------------------------- |
| [`cdc_to_pit.py`](cdc_to_pit.py)           | Normalize CDC events and build point-in-time rows.               |
| [`binlog_realtime.py`](binlog_realtime.py) | Process binlog-style CDC events with checkpoints and watermarks. |

Private `_...` directories hold implementation support for those public modules.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.cdc_pit.cdc_to_pit
di-effect repo workflow examples --example examples.data_platform.cdc_pit.binlog_realtime
```

## Related Subjects

- [`../ingestion/`](../ingestion/): source connectors feeding CDC/PIT examples.
- [`../quant/`](../quant/): quant workflows that consume point-in-time data.

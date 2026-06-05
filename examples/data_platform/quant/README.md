# Quant Examples

`quant/` owns data-platform examples for quantitative market-data workflows.

## Public Examples

| File                                                   | Focus                                                                                 |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| [`daily_factor_pipeline.py`](daily_factor_pipeline.py) | End-to-end daily factor workflow with CDC/PIT, quality checks, and multi-sink output. |
| [`fundamental_pit.py`](fundamental_pit.py)             | Point-in-time fundamentals workflow.                                                  |
| [`minute_bars.py`](minute_bars.py)                     | Intraday bar aggregation and factor calculation.                                      |
| [`tick_snapshot.py`](tick_snapshot.py)                 | Tick-level snapshot processing.                                                       |

Private `_...` directories hold implementation support for those public modules.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.quant.daily_factor_pipeline
di-effect repo workflow data-platform examples --include-e2e
```

## Related Subjects

- [`../cdc_pit/`](../cdc_pit/): point-in-time semantics used by quant workflows.
- [`../fusion/`](../fusion/): multi-source merge patterns used by quant workflows.
- [`../observability/`](../observability/): monitoring examples for quant pipelines.

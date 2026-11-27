# Quant Examples

`quant/` owns quant-like data-platform examples that exercise the current LTS capability path. The
public modules build market-data workflows; private support modules compile the daily-factor
scenario once and project the compiled source into provider payload bundles.

Current support ends at repo-owned planning, projection, and local proof/evidence refs. DolphinDB,
Airflow, Dagster, Prefect, DolphinScheduler, warehouses, metadata portals, lineage systems, and
model registries are downstream or target-design boundaries unless a separate adapter proof promotes
them.

`fundamental_pit.py`, `minute_bars.py`, and `tick_snapshot.py` are payload runners.
`daily_factor_pipeline.py` is the opt-in e2e payload runner and is excluded from the default
data-platform examples workflow.

## Public Examples

| File                                                   | Current role                                                                                      |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------- |
| [`daily_factor_pipeline.py`](daily_factor_pipeline.py) | Daily factor reference workflow with CDC/PIT, quality, multi-sink output, and projection support. |
| [`fundamental_pit.py`](fundamental_pit.py)             | Point-in-time fundamentals workflow.                                                              |
| [`minute_bars.py`](minute_bars.py)                     | Intraday bar aggregation and factor calculation.                                                  |
| [`tick_snapshot.py`](tick_snapshot.py)                 | Tick-level snapshot processing.                                                                   |

Private `_...` directories hold implementation support for those public modules.

---

## Current LTS Lowering

The daily-factor orchestration support follows the current chain:

```text
PipelineSpec -> CompiledOrchestrationSource -> OrchestrationProjectionBundle
```

The compiled-source builder calls `compile_orchestration_source(...)` before Airflow, Dagster,
Prefect, or DolphinScheduler projection bundles are built. Those bundles prove adapter payload
shape; they do not execute the providers.

---

## Run

```bash
python -m examples.data_platform.quant.fundamental_pit
python -m examples.data_platform.quant.minute_bars
python -m examples.data_platform.quant.tick_snapshot
```

Run `python -m examples.data_platform.quant.daily_factor_pipeline` (opt-in e2e) only in an
integration environment with the optional e2e dependencies and services available.

---

## Related Subjects

- [`../cdc_pit/`](../cdc_pit): point-in-time semantics used by quant workflows.
- [`../fusion/`](../fusion): multi-source merge patterns used by quant workflows.
- [`../observability/`](../observability): monitoring examples for quant pipelines.
- [`../hot_path/`](../hot_path): hot-path specs that share the compile-before-projection rule.

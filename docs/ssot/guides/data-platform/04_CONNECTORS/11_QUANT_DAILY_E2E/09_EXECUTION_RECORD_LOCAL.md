# Execution Record (Local)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Capture an actual run with inputs and outputs.

- **Date**: 2026-02-03 (local)
- **Trade date**: 2026-01-02
- **Artifacts dir**: `var/artifacts/e2e/<trade_date>/` Command (with env):

```text
DI_EFFECT_IT_MYSQL_HOST=localhost
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=ChangeMe_123!
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=ChangeMe_123!
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_ARTIFACTS_DIR=var/artifacts/e2e
RUN-80 examples.quant_scenarios.daily_factor_pipeline
```

Result (stdout):

```text
name: a_share_daily_e2e
rows_in: 6
cdc_events: 4
zipper_rows: 9
factor_rows: 5
as_of_ts: 2026-01-02T16:00:00
sinks_written: {'zipper': True, 'factor_csv': True, 'checkpoint': True, 'watermark': True, 'quality_snapshot': True, 'quality_factor': True}
dolphindb: {'enabled': False, 'error': None}
```

Artifacts produced:

```text
a_share_daily_zipper.json
a_share_factor_daily.csv
a_share_factor_daily.json
cdc_checkpoint.json
cdc_watermark.json
factor_stats.json
quality_snapshot.json
quality_factor.json
script_registry.json
snapshot_checkpoint.json
zipper_state.json
```

Notes:

- DolphinDB runtime was not enabled in the Python 3.13 run because the `dolphindb` package is
  unavailable for that interpreter; the demo fell back to the Python factor path.

## Execution Record (Py312 + DolphinDB)

- **Date**: 2026-02-03 (local)
- **Python**: 3.12
- **Trade date**: 2026-01-02
- **Artifacts dir**: `var/artifacts/e2e/py312/<trade_date>/` Command (conda env `py312`; RUN-21 with
  `--include-e2e`):

```text
DI_EFFECT_IT_MYSQL_HOST=localhost
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=ChangeMe_123!
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=ChangeMe_123!
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_ARTIFACTS_DIR=var/artifacts/e2e/py312
RUN-21 --include-e2e
```

Result (stdout):

```text
name: a_share_daily_e2e
rows_in: 6
cdc_events: 4
zipper_rows: 9
factor_rows: 5
as_of_ts: 2026-01-02T16:00:00
sinks_written: {'zipper': True, 'factor_csv': True, 'checkpoint': True, 'watermark': True, 'quality_snapshot': True, 'quality_factor': True}
dolphindb: {'enabled': True, 'error': None}
```

# Run Evidence (Local Airflow 3, 2026-02-09)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Capture a concrete run with artifacts and counts.

Run metadata:

- Airflow: `3.1.6` (api-server + dag-processor)
- DAG run: `manual__20260209_airflow_e2e`
- Trade date: `2026-02-09`
- Airflow tasks (fine-grained): `seed_mysql_snapshot` -> `extract_mysql_snapshot` ->
  `quality_snapshot` -> `build_cdc` -> `merge_zipper` -> `load_zipper_ddb` -> `compute_factor` ->
  `quality_factor` -> `load_factor_csv` -> `cleanup_xcom`

Task outputs:

- CDC: `zipper_rows=9` (5 baseline + 4 CDC events)
- Factor: `factor_rows=5`, `factor_csv=True`, `factor_stats.count=5`

DolphinDB counts:

- DolphinDB disabled (`DI_EFFECT_E2E_USE_DOLPHINDB=0`).

Artifacts:

- `var/artifacts/e2e/airflow/<trade_date>/cdc_checkpoint.json`
- `var/artifacts/e2e/airflow/<trade_date>/cdc_watermark.json`
- `var/artifacts/e2e/airflow/<trade_date>/a_share_factor_daily.csv`
- `var/artifacts/e2e/airflow/<trade_date>/factor_stats.json`
- `var/artifacts/e2e/airflow/<trade_date>/quality_snapshot.json`
- `var/artifacts/e2e/airflow/<trade_date>/quality_factor.json`
- `var/artifacts/e2e/airflow/<trade_date>/snapshot_checkpoint.json`
- `var/artifacts/e2e/airflow/<trade_date>/zipper_state.json`

Note: XCom externalization only triggers when payloads exceed `DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES`.

Sample factor CSV:

```text
ret,symbol,zscore,trade_date
0.027184852023954598,000001.SZ,1.9384614106464682,2026-02-09
0.007290838862296534,000300.SH,-0.13018892458529177,2026-02-09
0.005189165716767086,300750.SZ,-0.34872838274883144,2026-02-09
0.00018743264139442495,600000.SH,-0.8688264001288039,2026-02-09
0.0028619774802063347,600519.SH,-0.5907177031835411,2026-02-09
```

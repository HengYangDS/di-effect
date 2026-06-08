# Data Platform - Quant Daily E2E

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)
- [Purpose](#purpose)
- [Scenario Snapshot](#scenario-snapshot)
- [End-to-End Flow](#end-to-end-flow)
- [Data Model (PIT + Factor)](#data-model-pit--factor)
- [Pipeline DSL (Python)](#pipeline-dsl-python)
- [DolphinDB Script](#dolphindb-script)
- [Execution (Docker + Env + Run)](#execution-docker--env--run)
- [Validation Checklist](#validation-checklist)
- [Orchestration and Researcher Flow](#orchestration-and-researcher-flow)
- [Evidence Bundle](#evidence-bundle)

---

## Purpose

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Goal**: Validate a full quant daily ETL path with overwrite writes, CDC + PIT zipper merge,
> DolphinDB factor computation, and CSV export.

This E2E scenario uses A-share daily snapshots landing in MySQL, derives CDC events, merges into a
PIT zipper table, calculates a cross-sectional factor in DolphinDB, and exports the factor to CSV.

---

## Scenario Snapshot

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)
- Source: MySQL daily snapshots with overwrite writes (`REPLACE INTO`).
- CDC: snapshot diff produces create/update events with stable sequence.
- Binlog CDC (optional): `source.type=binlog` + `register_binlog_io` supports JSONL binlog ingestion
  with per-table `source.pk`.
- PIT: zipper table in DolphinDB (ODS) preserves point-in-time history with
  `valid_from_ts`/`valid_to_ts` as-of filters.
- Compute: DolphinDB `.dos` script calculates cross-sectional factor.
- Sink: factor results dumped to CSV, plus checkpoint + watermark artifacts.
- Fallback: when DolphinDB is disabled, factor is computed in Python and exported.

---

## End-to-End Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Make the batch flow explicit from snapshot to PIT to factor export.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([MySQL Snapshot]) --> Diff["CDC Diff"]
 Diff --> Zipper["PIT Merge"]
 Zipper --> Ods["Zipper ODS"]
 Ods --> Factor["Factor Calc"]
 Factor --> Csv["CSV Sink"]
 Ods --> Ddb["DolphinDB"]
 Factor --> Ddb
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#1e1b4b
 class Start step
 class Diff,Zipper,Ods,Factor,Csv,Ddb step
 class Start terminal
```

---

## Data Model (PIT + Factor)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Keep PIT zipper and factor schema aligned with the pipeline outputs.

| Table                               | Responsibility         | Notes                                                                                                            |
| ----------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `dfs://ods/a_share_daily_zipper`    | PIT zipper history     | `pk`, `payload`, `valid_from_ts`, `valid_to_ts`, `is_current` (as-of via `valid_from_ts <= as_of < valid_to_ts`) |
| `dfs://factor/a_share_factor_daily` | Cross-sectional factor | `trade_date`, `symbol`, `ret`, `zscore`                                                                          |

Checkpoint + watermark artifacts are persisted alongside the run:

| Artifact                | Responsibility          | Notes                         |
| ----------------------- | ----------------------- | ----------------------------- |
| `cdc_checkpoint.json`   | Resume point for CDC    | last source + ingest position |
| `cdc_watermark.json`    | Job watermark           | event time + updated_at       |
| `factor_stats.json`     | Factor stats            | mean/sigma/count              |
| `quality_snapshot.json` | Snapshot quality report | row_count + schema checks     |
| `quality_factor.json`   | Factor quality report   | row_count + schema checks     |

---

## Pipeline DSL (Python)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Show the orchestration spec with CDC + PIT + factor sinks.

File:
[`examples/data_platform/quant/daily_factor_pipeline.py`][example-daily-factor-pipeline-implementation]

```python
spec = (
    pipeline(
        "a_share_daily_e2e",
        metadata={
            "partition.granularity": "day",
        },
        run_context=build_run_context(trade_date="2026-01-02"),
        require_run_context=True,
    )
    .schedule("@daily")
    .steps(
        extract,
        quality_snapshot,
        build_cdc,
        merge_zipper,
        compute_factor,
        quality_factor,
        load_zipper,
        load_factor_ddb,
        load_factor_csv,
    )
    .build()
)
```

---

## DolphinDB Script

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Capture the in-db factor logic and script submission entry point.

Resource URI: `res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1`

```text
def calc_daily_factor_asof(td, source_table, target_table, as_of_ts) {
    as_of = as_of_ts
    if (as_of == "") {
        as_of = td + "T16:00:00"
    }
    t = select * from loadTable("dfs://ods", source_table)
        where trade_date = td and op != `d and valid_from_ts <= as_of and valid_to_ts > as_of
    if (rows(t) == 0) {
        return table(1:0, `trade_date`symbol`ret`zscore, [STRING, STRING, DOUBLE, DOUBLE])
    }
    t = select trade_date, symbol, (close / open - 1.0) as ret from t
    stats = select avg(ret) as mu, std(ret) as sigma from t
    t = select trade_date, symbol, ret, (ret - stats.mu[0]) / stats.sigma[0] as zscore from t
    tableInsert(loadTable("dfs://factor", target_table), t)
    return t
}

def calc_daily_factor(td, source_table, target_table) {
    return calc_daily_factor_asof(td, source_table, target_table, td + "T16:00:00")
}
```

> **Note**: The Python demo ensures the target table exists before invoking the script. If you
> register a DolphinDB function view, do so with admin privileges outside the demo.

Optional function view registration (admin console):

```text
createFunctionView('calc_daily_factor')
```

You can also register the as-of variant if you need explicit overrides:

```text
createFunctionView('calc_daily_factor_asof')
```

---

## Execution (Docker + Env + Run)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Provide a reproducible runbook for local E2E validation.

Start integration services ([RUN-40](../../reference/runbook-registry.md); add `--profile heavy` for
MSSQL/DolphinDB).

Env vars (minimum):

```text
DI_EFFECT_IT_MYSQL_HOST=localhost
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
```

Note: If required MySQL env vars are missing, the demo attempts to load
`.config/env/integration/.env.integration.local` (fallback
[`.config/env/integration/.env.integration.example`][config-env-integration]).

Optional DolphinDB:

```text
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=__SET_ME__
```

Note: the integration compose includes a DolphinDB bootstrap that switches the admin password to
`__SET_ME__`.

Optional artifacts:

```text
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_RESET_DOLPHINDB=1
DI_EFFECT_E2E_ARTIFACTS_DIR=/abs/path/to/var/artifacts/e2e
```

Optional PIT as-of override:

```text
RunContext drives as-of determinism; override by building a custom run_context:

python - <<'PY'
import logging
from pathlib import Path

from examples.data_platform.quant._daily_factor_pipeline._pipeline.pipelines import _build_quant_daily_pipeline
from examples.data_platform._runtime._run_context import build_run_context

logging.basicConfig(level='INFO', format='%(message)s')
logger = logging.getLogger(__name__)

run_context = build_run_context(trade_date='2026-01-02', as_of_ts='2026-01-02T15:00:00')
spec = _build_quant_daily_pipeline(
    checkpoint_path=Path('var/artifacts/e2e/<trade_date>/snapshot_checkpoint.json'),
    trade_date='2026-01-02',
    run_context=run_context,
)
logger.info(spec.run_context)
PY
```

Run the demo:

Canonical example runner: [RUN-21](../../reference/runbook-registry.md) with e2e enabled.

```bash
di-effect repo workflow data-platform examples --include-e2e
```

---

## Execution Record (Local)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Capture an actual run with inputs and outputs.

- **Date**: 2026-02-03 (local)
- **Trade date**: 2026-01-02
- **Artifacts dir**: `var/artifacts/e2e/<trade_date>/` Command (with env):
- Canonical example runner: [RUN-21](../../reference/runbook-registry.md) with e2e enabled.

```bash
DI_EFFECT_IT_MYSQL_HOST=localhost
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=__SET_ME__
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_ARTIFACTS_DIR=var/artifacts/e2e
di-effect repo workflow data-platform examples --include-e2e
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
code_artifacts.json
snapshot_checkpoint.json
zipper_state.json
```

Notes:

- DolphinDB runtime was not enabled in the Python 3.13 run because the `dolphindb` package is
  unavailable for that interpreter; the demo fell back to the Python factor path.

---

## Execution Record (Py312 + DolphinDB)

- **Date**: 2026-02-03 (local)
- **Python**: 3.12
- **Trade date**: 2026-01-02
- **Artifacts dir**: `var/artifacts/e2e/py312/<trade_date>/` Command (Python 3.12 lane;
  [RUN-21](../../reference/runbook-registry.md) with `--include-e2e`):

```text
DI_EFFECT_IT_MYSQL_HOST=host
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=__SET_ME__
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

---

## Validation Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)
- `rows_in` = 6 daily rows after overwrite + insert.
- `cdc_events` = 4 (3 updates + 1 create).
- `zipper_rows` = 9 (baseline + updates in zipper history).
- `factor_rows` = 5 (as-of at 16:00 with no look-ahead).
- `as_of_ts` = `2026-01-02T16:00:00` by default (override via env).
- CSV + checkpoint + watermark outputs exist.
- Quality reports (`quality_snapshot`, `quality_factor`) are `ok=true`.
- If DolphinDB is enabled, `dolphindb.enabled` is true and `dolphindb.error` is empty.

---

## Orchestration and Researcher Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

> **Section Goal**: Show Airflow scheduling export and `.dos` script submission.

Airflow export (dict):

```python
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source

adapter = AirflowAdapter()
compiled = compile_orchestration_source(spec, None)
payload = adapter.export(compiled)
```

Airflow DAG (local docker):

- Compose: [`tools/airflow/docker-compose.airflow.yml`][workflow-docker-compose-airflow-config]
  ([RUN-28](../../reference/runbook-registry.md))
- DAG file:
  [`di_effect_tooling.tools.airflow.workflows.quant_daily.dag`][implementation-dag-implementation]
- Default URL: `http://localhost:8084` (admin/SET_ME)
- MySQL dependency: start [RUN-33](../../reference/runbook-registry.md) (integration stack) so
  `mysql` + `mysql-bootstrap` create `admin`/`app` users; override `DI_EFFECT_IT_MYSQL_*` for
  external DBs.
- Airflow metadata DB: [RUN-33](../../reference/runbook-registry.md) provides `postgres`
  (LocalExecutor + Postgres).
- Airflow 3 runtime (API server replaces the previous webserver).
- DolphinDB is off by default in the Airflow compose; set `DI_EFFECT_E2E_USE_DOLPHINDB=1` only when
  [RUN-40](../../reference/runbook-registry.md) is started with `--profile heavy`.

The DAG is compiled from a PipelineSpec (SSOT) via the Airflow adapter and uses the compiled plan
order (topological). The Airflow example surface is an overlay on the canonical quant daily
PipelineSpec: it adds only Airflow-specific seed and cleanup tasks while reusing the shared business
graph. For the fine-grained run, each step is executed as a task (XCom-backed):

```python
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from examples.data_platform.quant._daily_factor_pipeline._airflow.execution import (
    _run_quant_daily_airflow_step,
)
from examples.data_platform.quant._daily_factor_pipeline._airflow.pipeline import (
    _build_quant_daily_airflow_pipeline,
)

spec = _build_quant_daily_airflow_pipeline()
compiled = compile_orchestration_source(spec, None)


def task_factory(_source, task):
    return {
        "python_callable": _run_quant_daily_airflow_step,
        "op_kwargs": {"step_name": task.name},
    }


dag = AirflowAdapter(export_format="dag", task_factory=task_factory).export(compiled)
```

Fine-grained XCom strategy:

- Default XCom size cap: 48 KB (`DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES`).
- Larger payloads are externalized to files under
  `var/artifacts/e2e/airflow/<trade_date>/xcom/<run_id>/`.
- Optional override directory: `DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR`.
- Optional cleanup: `DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS` (remove older run dirs).
- References are stored in XCom and materialized on downstream tasks.

Fine-grained compilation (other orchestrators):

- Dagster:
  [`di_effect_tooling.tools.dagster.workflows.repository`][implementation-repository-implementation]
  projects the canonical orchestration compilation plan into Dagster jobs.
- Prefect: `di-effect tools prefect quant-daily run` runs the Prefect flow projected from the same
  compiled plan.
- DolphinScheduler: `di-effect tools dolphinscheduler quant-daily export` exports a definition or
  API payload from the same compiled plan.

Run (local):

- Bring up Airflow stack ([RUN-28](../../reference/runbook-registry.md)).
- Pause/unpause/trigger DAG `a_share_daily_factor` via [RUN-26](../../reference/runbook-registry.md)
  (preferred) or [RUN-29](../../reference/runbook-registry.md).
- Use `airflow dags list --local` to avoid duplicate rows (Airflow 3 retains multiple serialized DAG
  versions).
- Airflow enforces unique `(dag_id, logical_date)`; choose a new `--logical-date` or use
  [RUN-26](../../reference/runbook-registry.md) `--replace` to clear the old run before
  re-triggering.
- If you see `Logical date is in future`, pass a UTC logical date or include an explicit offset
  (example: `--logical-date 2026-02-10T01:58:03+00:00`).
- For CLI-triggered runs, use [RUN-26](../../reference/runbook-registry.md)
  `--wait --check-artifacts` to block until the run reaches a terminal state and verify outputs.
- If you see `Access denied for user 'app'`, rerun `mysql-bootstrap`
  ([RUN-33](../../reference/runbook-registry.md)) or switch `DI_EFFECT_IT_MYSQL_USER=admin`.

---

## Troubleshooting (MySQL auth)

- Symptom: `Access denied for user 'app'@...` in Airflow task logs.
- Fix: run [RUN-42](../../reference/runbook-registry.md) to recreate MySQL users, then confirm
  `DI_EFFECT_IT_MYSQL_USER`/`DI_EFFECT_IT_MYSQL_PASSWORD` match
  `.config/env/integration/.env.integration.local`.
- Local workaround: use `DI_EFFECT_IT_MYSQL_USER=admin` for the integration stack defaults.
- If you changed env or compose settings, restart the Airflow container so the updated
  `DI_EFFECT_IT_MYSQL_*` values are loaded.

Logs + artifacts:

- Logs: `/opt/airflow/logs/dag_id=a_share_daily_factor`
- Artifacts: `var/artifacts/e2e/airflow/<trade_date>/`

Researcher code artifacts (emits `code_artifacts.json`):

```python
from examples.data_platform.quant._daily_factor_pipeline._e2e.code_artifacts import (
    _register_code_artifacts,
)

_register_code_artifacts(base_dir)
```

---

## Evidence Bundle

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)
- Example:
  [`examples/data_platform/quant/daily_factor_pipeline.py`][example-daily-factor-pipeline-implementation]
- SQL: `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1`
- DolphinDB script: `res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1`
- E2E test: `tests/e2e/data_platform/test_quant_daily_e2e.py::test_quant_daily_e2e_example`
  ([proof][proof-test-quant-daily-e2e-implementation])
- Local evidence: `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

---

## Run Evidence (Local Airflow 3, 2026-02-09)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](#data-platform---quant-daily-e2e)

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

[config-env-integration]: ../../../../.config/env/integration/.env.integration.example
[example-daily-factor-pipeline-implementation]: ../../../../examples/data_platform/quant/daily_factor_pipeline.py
[implementation-dag-implementation]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/workflows/quant_daily/dag.py
[implementation-repository-implementation]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/tools/dagster/workflows/repository.py
[proof-test-quant-daily-e2e-implementation]: ../../../../tests/e2e/data_platform/test_quant_daily_e2e.py
[workflow-docker-compose-airflow-config]: ../../../../tools/airflow/docker-compose.airflow.yml

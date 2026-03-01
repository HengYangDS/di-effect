# Orchestration and Researcher Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Show Airflow scheduling export and `.dos` script submission.

Airflow export (dict):

```python
from di_effect_orchestration.airflow import AirflowAdapter

adapter = AirflowAdapter()
payload = adapter.export(spec)
```

Airflow DAG (local docker):

- Compose: `tools/airflow/docker-compose.airflow.yml` (RUN-28)
- DAG file: `tools/airflow/dags/quant_daily_dag.py`
- Default URL: `http://localhost:8080` (admin/ChangeMe_123!)
- MySQL dependency: start RUN-33 (integration stack) so `mysql` + `mysql-bootstrap` create
  `admin`/`app` users; override `DI_EFFECT_IT_MYSQL_*` for external DBs.
- Airflow metadata DB: RUN-33 provides `postgres` (LocalExecutor + Postgres).
- Airflow 3 runtime (API server replaces the previous webserver).
- DolphinDB is off by default in the Airflow compose; set `DI_EFFECT_E2E_USE_DOLPHINDB=1` only when
  RUN-40 is started with `--profile heavy`.

The DAG is compiled from a PipelineSpec (SSOT) via the Airflow adapter and uses the compiled plan
order (topological). For the fine-grained run, each step is executed as a task (XCom-backed):

```python
from di_effect_orchestration.airflow import AirflowAdapter
from examples.quant_scenarios.daily_factor_pipeline import (
    _build_quant_daily_airflow_pipeline,
)
from examples.quant_scenarios.daily_factor_pipeline import _run_quant_daily_airflow_step

spec = _build_quant_daily_airflow_pipeline()


def task_factory(_spec, step, _payload):
    return {
        "python_callable": _run_quant_daily_airflow_step,
        "op_kwargs": {"step_name": step.name},
    }


dag = AirflowAdapter(export_format="dag", task_factory=task_factory).export(spec)
```

Fine-grained XCom strategy:

- Default XCom size cap: 48 KB (`DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES`).
- Larger payloads are externalized to files under
  `var/artifacts/e2e/airflow/<trade_date>/xcom/<run_id>/`.
- Optional override directory: `DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR`.
- Optional cleanup: `DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS` (remove older run dirs).
- References are stored in XCom and materialized on downstream tasks.

Fine-grained compilation (other orchestrators):

- Dagster: `tools/dagster/flows/repo.py` compiles each step into an op based on `PipelineSpec`.
- Prefect: `tools/prefect/flows/quant_daily_flow.py` compiles each step into a task and sets
  dependencies.
- DolphinScheduler: `tools/dolphinscheduler/flows/quant_daily_export.py` exports a fine-grained
  payload with tasks + edges.

Run (local):

- Bring up Airflow stack (RUN-28).
- Pause/unpause/trigger DAG `a_share_daily_factor` via RUN-26 (preferred) or RUN-29.
- Use `airflow dags list --local` to avoid duplicate rows (Airflow 3 retains multiple serialized DAG
  versions).
- Airflow enforces unique `(dag_id, logical_date)`; choose a new `--logical-date` or use
  `RUN-26 --replace` to clear the old run before re-triggering.
- If you see `Logical date is in future`, pass a UTC logical date or include an explicit offset
  (example: `--logical-date 2026-02-10T01:58:03+00:00`).
- For CLI-triggered runs, use `RUN-26 --wait --check-artifacts` to block until the run reaches a
  terminal state and verify outputs.
- If you see `Access denied for user 'app'`, rerun `mysql-bootstrap` (RUN-33) or switch
  `DI_EFFECT_IT_MYSQL_USER=admin`.

## Troubleshooting (MySQL auth)

- Symptom: `Access denied for user 'app'@...` in Airflow task logs.
- Fix: run RUN-42 to recreate MySQL users, then confirm
  `DI_EFFECT_IT_MYSQL_USER`/`DI_EFFECT_IT_MYSQL_PASSWORD` match
  `.config/env/integration/.env.integration.local`.
- Local workaround: use `DI_EFFECT_IT_MYSQL_USER=admin` for the integration stack defaults.
- If you changed env or compose settings, restart the Airflow container so the updated
  `DI_EFFECT_IT_MYSQL_*` values are loaded.

Logs + artifacts:

- Logs: `/opt/airflow/logs/dag_id=a_share_daily_factor`
- Artifacts: `var/artifacts/e2e/airflow/<trade_date>/`

Researcher script registry (emits `script_registry.json`):

```python
from examples.quant_scenarios.daily_factor_pipeline import _register_scripts

_register_scripts(base_dir)
```

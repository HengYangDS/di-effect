# Orchestration Skeletons (Hot and Cold)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Show minimal orchestration layouts for L1 and L3.

Dagster (L1 hot path, micro-batch):

```python
from dagster import asset, Definitions


@asset
def ingest_tick_events(context):
    context.log.info("Read tick stream, write tick_ods")


@asset
def minute_base_v0(ingest_tick_events):
    return "minute_base written"


@asset
def minute_patch(minute_base_v0):
    return "minute_patch written"


@asset
def hot_sla_monitor(minute_base_v0):
    return {"hot.e2e_latency_ms": 0}


defs = Definitions(
    assets=[ingest_tick_events, minute_base_v0, minute_patch, hot_sla_monitor]
)
```

Airflow (L3 nightly reconcile and PIT final):

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime


def reconcile_minute_patch():
    pass


def pit_finalize():
    pass


with DAG(
    "hot_path_reconcile", start_date=datetime(2026, 1, 1), schedule="0 3 * * *"
) as dag:
    t1 = PythonOperator(
        task_id="reconcile_minute_patch", python_callable=reconcile_minute_patch
    )
    t2 = PythonOperator(task_id="pit_finalize", python_callable=pit_finalize)
    t1 >> t2
```

Notes:

- L1 uses dedicated queues and resource caps (`resource.queue=hot_path`).
- L3 runs during low-traffic windows; backfills are gated by PIT checks.

Reference skeletons:

- [tools/dagster/flows/repo.py](../../../../../tools/dagster/flows/repo.py) - hot path L1 skeleton
  job.
- [tools/airflow/dags/hot_path_reconcile_dag.py](../../../../../tools/airflow/dags/hot_path_reconcile_dag.py)
  \- L3 reconcile + PIT finalize DAG.

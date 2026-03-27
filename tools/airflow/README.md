# Airflow Tooling

Purpose: local Airflow stack for DAG-oriented orchestration experiments and operator validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.airflow.yml`](docker-compose.airflow.yml)
- DAGs: [`dags/hot_path_reconcile_dag.py`](dags/hot_path_reconcile_dag.py), [`dags/quant_daily_dag.py`](dags/quant_daily_dag.py)
- Helper script: [`scripts/run_airflow.sh`](scripts/run_airflow.sh)

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/airflow/docker-compose.airflow.yml up -d
```

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/airflow/docker-compose.airflow.yml down
```

---

## State

- `var/tools/airflow/`

---

## Notes

- Use this stack when validating Airflow-specific behavior; it is not part of the default proof lane.

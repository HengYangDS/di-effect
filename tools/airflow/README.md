# Airflow Tooling

Purpose: local Airflow stack for DAG-oriented orchestration experiments and operator validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.airflow.yml`](docker-compose.airflow.yml)
- DAG modules:
  [`di_effect_tooling.tools.airflow.workflows.hot_path_reconcile.dag`][implementation-hot-path-reconcile-dag],
  [`di_effect_tooling.tools.airflow.workflows.quant_daily.dag`][implementation-quant-daily-dag]
- Container runtime command: `di-effect tools airflow run`

---

## Start

```bash
di-effect tools stacks up airflow
```

---

## Stop

```bash
di-effect tools stacks down airflow
```

---

## State

- `var/tools/airflow/`

---

## Notes

- Use this stack when validating Airflow-specific behavior; it is not part of the default proof
  lane.
- DAG surfaces under `di_effect_tooling.tools.airflow.workflows` are expected to compile through
  `di_effect_orchestration.platforms.airflow.AirflowAdapter` rather than constructing Airflow
  operators or dependency graphs directly in the tool layer.

[implementation-hot-path-reconcile-dag]: ../../packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/workflows/hot_path_reconcile/dag.py
[implementation-quant-daily-dag]: ../../packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/workflows/quant_daily/dag.py

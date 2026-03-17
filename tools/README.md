# Tools

Configuration-only home for local tool stacks (compose files and templates). Runtime state belongs
under `var/tools/<tool>/`.

Migration note (2026-03-17):

1. `tools/agentic/` currently includes legacy transitional components (`TaskMaster`, `SpecKitty`,
   `GSD`) kept for short migration windows.
2. Target state is local-first decoupling with removal of those legacy runtime components from
   active paths.
3. New runtime additions should avoid introducing new dependencies on legacy components.
4. Migration authority:
   `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`.

## Rules

- Keep `tools/` config-only; never commit logs, DBs, or caches here.
- Route tool state to `var/tools/<tool>/` (compose mounts should follow this).
- Ensure `PYTHONPYCACHEPREFIX=var/cache/pycache` so bytecode does not land in `tools/`.
- If state appears under `tools/`, move it with RUN-52; remove caches with RUN-51.
- Compose naming convention:
  `name: di-effect-<stack>` for each compose file (stable Docker Desktop grouping, no cross-stack
  collision).
- Container naming convention:
  keep deterministic `container_name: di-effect-...` only when scripts/docs depend on direct
  `docker exec <container>` usage; otherwise prefer service names via `docker compose exec`.

---

## Env

- Tool stacks read from `.config/env/tools/.env.tools.local` (copy from `.env.tools.example`).

- Start stacks with:

  ```bash
  docker compose --env-file .config/env/tools/.env.tools.local -f tools/<tool>/docker-compose.<tool>.yml up
  ```

---

## Layout

- `tools/airflow/`: Airflow compose + DAG stubs; state in `var/tools/airflow/`.
- `tools/agentic/`: OpenSpec + legacy transitional TaskMaster/SpecKitty + optional SpecFact/GSD
  adapter stack (scheduled for residue cleanup); state in `var/tools/agentic/`.
- `tools/autonomy/`: Docker-only autonomy runtime stack (scheduler service + dev UX scripts);
  state in `var/tools/autonomy/`.
- `tools/bi/`: BI stacks (Superset/Metabase); state in `var/tools/bi/{superset,metabase}`.
- `tools/dagster/`: Dagster config; state in `var/tools/dagster/`.
- `tools/datahub/`: DataHub config; state in `var/tools/datahub/`.
- `tools/data_map/`: Data map stack; state in `var/tools/data_map/`. See `tools/data_map/README.md`
  for scripts.
- `tools/dbt/`: dbt config; state in `var/tools/dbt/`.
- `tools/dolphindb/`: DolphinDB scripts; state in `var/tools/dolphindb/`.
- `tools/dolphinscheduler/`: DolphinScheduler config; state in `var/tools/dolphinscheduler/`.
- `tools/integration/`: shared services (Postgres/MySQL/Redis/etc); state in
  `var/tools/integration/`.
- `tools/likec4/`: LikeC4 config; state in `var/tools/likec4/`.
- `tools/lineage/`: lineage utilities; state in `var/tools/lineage/`.
- `tools/monitoring/`: monitoring stack; state in `var/tools/monitoring/`.
- `tools/prefect/`: Prefect flows/config; state in `var/tools/prefect/`.
- `tools/youtrack/`: YouTrack local stack for agent team coordination; state in
  `var/tools/youtrack/`.

# Tools

Configuration-only home for local tool stacks (compose files and templates). Runtime state belongs
under `var/tools/<tool>/`.

Migration note (2026-03-17):

1. `tools/agentic/` is converged to OpenSpec-only runtime.
1. New runtime additions should avoid introducing dependencies on deprecated legacy components.
1. Migration authority:
   `docs/local-first-decoupling-blueprint/bp-004-implementation-program-and-legacy-erasure.md`.

---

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

- `.config/env/tools/.env.tools.example` is the SSOT for tool env defaults and direct env keys:
  every tracked runtime key used by `tools/**/docker-compose*.yml|yaml`, tool launcher scripts
  under `tools/**/scripts/*.sh`, and direct env consumers such as `tools/dbt/dbt_project.yml` /
  `tools/dbt/profiles.yml` should be declared there.

- Compose paths, compose project names, and shared runtime image tags belong in
  `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py`. `justfile`,
  hooks, and scripts should read them from there instead of repeating literals.

- Do not inline defaults in governed tool configs (`${VAR:-default}` / `env_var('VAR', 'default')`).
  If a container needs a different runtime-only alias than the host default, inject that alias in
  compose explicitly instead of adding a second tracked default source.

- Tool launcher scripts should require env values that already live in `.env.tools.example` instead
  of redeclaring shell-side fallbacks.

- Keep `.env.tools.local` key order aligned via
  `python -m scripts.maintenance.sync_tools_env_local --apply`.

- Start stacks with:

  ```bash
  docker compose --env-file .config/env/tools/.env.tools.local -f tools/<tool>/docker-compose.<tool>.yml up
  ```

---

## Layout

Layout order follows the same capability-domain SSOT as
`di_effect_tooling.repo.env.TOOLS_ENV_SECTION_ORDER`: keep neighboring capabilities adjacent.

### Runtime Foundations

- `tools/agentic/`: OpenSpec runtime stack; state in `var/tools/agentic/`.
- `tools/autonomy/`: Docker-only autonomy runtime stack (scheduler service + dev UX scripts);
  state in `var/tools/autonomy/`.
- `tools/mcp/`: MCP server templates/examples and install docs; runtime state in `var/tools/mcp/`.

### Shared Integrations

- `tools/integration/`: shared services (Postgres/MySQL/Redis/etc); state in
  `var/tools/integration/`.

### DAG / Scheduler Tools

- `tools/airflow/`: Airflow compose + DAG stubs; state in `var/tools/airflow/`.
- `tools/dagster/`: Dagster config; state in `var/tools/dagster/`.
- `tools/prefect/`: Prefect flows/config; state in `var/tools/prefect/`.
- `tools/dolphinscheduler/`: DolphinScheduler config; state in `var/tools/dolphinscheduler/`.

### Data and Metadata

- `tools/dbt/`: dbt config; state in `var/tools/dbt/`.
- `tools/datahub/`: DataHub config; state in `var/tools/datahub/`.
- `tools/data_map/`: Data map stack; state in `var/tools/data_map/`. See `tools/data_map/README.md`
  for scripts.
- `tools/dolphindb/`: DolphinDB scripts; state in `var/tools/dolphindb/`.
- `tools/lineage/`: lineage utilities; state in `var/tools/lineage/`.

### Analytics and Observability

- `tools/bi/`: BI stacks (Superset/Metabase); state in `var/tools/bi/{superset,metabase}`.
- `tools/monitoring/`: monitoring stack; state in `var/tools/monitoring/`.

### Work-Tracking Coordination

- `tools/youtrack/`: YouTrack local stack for agent team coordination; state in
  `var/tools/youtrack/`.

### Supporting Tooling

- `tools/likec4/`: LikeC4 config; state in `var/tools/likec4/`.

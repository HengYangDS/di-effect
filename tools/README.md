# Tools

Configuration-only home for local tool stacks (compose files and templates). Runtime state belongs
under `var/tools/<tool>/`.

Migration note (2026-03-17):

1. [Agentic toolchain stack](agentic/README.md) is converged to OpenSpec-only runtime.
1. New runtime additions should avoid introducing dependencies on deprecated legacy components.
1. Migration authority:
   [bp-004 implementation program and legacy erasure](../docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md).

---

## Rules

- Keep the tools tree config-only; never commit logs, DBs, or caches here.
- Route tool state to `var/tools/<tool>/` (compose mounts should follow this).
- Ensure `PYTHONPYCACHEPREFIX=var/cache/pycache` so bytecode does not land in the tools tree.
- If state appears under the tools tree, move it with [RUN-52](../docs/guides/reference/runbook-registry.md); remove caches with [RUN-51](../docs/guides/reference/runbook-registry.md).
- Compose naming convention:
  `name: di-effect-<stack>` for each compose file (stable Docker Desktop grouping, no cross-stack
  collision).

- Container naming convention:
  keep deterministic `container_name: di-effect-...` only when [scripts/docs/](../scripts/docs/) depend on direct
  `docker exec <container>` usage; otherwise prefer service names via `docker compose exec`.

---

## Env

- Tool stacks read from the local `.env.tools.local` override (copy from the tracked template [`.config/env/tools/.env.tools.example`](../.config/env/tools/.env.tools.example)).
- [`.config/env/tools/.env.tools.example`](../.config/env/tools/.env.tools.example) is the SSOT for tool env defaults and direct env keys:
  every tracked runtime key used by `tools/**/docker-compose*.yml|yaml`, tool launcher scripts
  under `tools/**/scripts/*.sh`, and direct env consumers such as [`tools/dbt/dbt_project.yml`](dbt/dbt_project.yml) /
  [`tools/dbt/profiles.yml`](dbt/profiles.yml) should be declared there.

- Compose paths, compose project names, and shared runtime image tags belong in
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py`](../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py). `justfile`,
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

## Tool Stack Posture

- Canonical stack posture lives in
  [`.config/tooling/repo/tool_stack_registry.toml`](../.config/tooling/repo/tool_stack_registry.toml).

- `tier` answers whether a stack is `primary`, `extended`, or `exploratory`.
- `proof_lane` answers whether the repo treats that stack as `default`, `scheduled`, or `manual`
  proof.

- `default_enabled` distinguishes default-path stacks from opt-in surfaces.
- [`scripts/checks/check_tool_stack_drift.py`](../scripts/checks/check_tool_stack_drift.py)
  enforces that every [`tools/`](./) stack directory (`tools/<stack>/`) is declared and that
  posture semantics stay consistent.

- `scheduled` is intentionally unused until a stack has recurring proof wired into the repo's
  actual execution lanes; config presence alone is not enough.

---

## Unified Launcher

- List tracked operational surfaces:
  `python -m di_effect_tooling.tools.stacks list`

- Inspect one stack:
  `python -m di_effect_tooling.tools.stacks show <stack>`

- Start/stop/status common stacks through the canonical launcher:
  `python -m di_effect_tooling.tools.stacks up <stack>`
  `python -m di_effect_tooling.tools.stacks down <stack>`
  `python -m di_effect_tooling.tools.stacks ps <stack>`

- Run arbitrary compose-backed actions through the registry surface:
  `python -m di_effect_tooling.tools.stacks run agentic exec -- openspec openspec --version`

- Multi-variant stacks must select a variant explicitly:
  `python -m di_effect_tooling.tools.stacks up bi --variant metabase`

- Specialized stacks keep their native semantics under the unified entrypoint:
  `autonomy` delegates to runtime managers,
  `mcp` delegates to `python -m di_effect_tooling.mcp`,
  `likec4` delegates to `python -m di_effect_tooling.tools.likec4`,
  and `dolphindb` delegates to tracked helper scripts.

- `just` wrappers mirror the same surface:
  `tool-stacks`, `tool-stack-show`, `tool-stack-command`, `tool-stack-run`,
  `tool-stack-up`, `tool-stack-down`, and `tool-stack-ps`.

---

## Layout

Layout order follows the same capability-domain SSOT as
`di_effect_tooling.repo.env.TOOLS_ENV_SECTION_ORDER`: keep neighboring capabilities adjacent.

### Runtime Foundations

- [Agentic toolchain stack](agentic/README.md): OpenSpec runtime stack; state in `var/tools/agentic/`.
- [Autonomy runtime](autonomy/README.md): Docker-only autonomy runtime stack (scheduler service + dev UX scripts);
  state in `var/tools/autonomy/`.

- [MCP tooling](mcp/README.md): generated MCP examples and install docs; tracked MCP SSOT under [`.config/tooling/mcp/`](../.config/tooling/mcp/); runtime state in `var/tools/mcp/`.

### Shared Integrations

- [Integration subtree](integration/README.md): shared services (Postgres/MySQL/Redis/etc); state in
  `var/tools/integration/`.

### DAG / Scheduler Tools

- [Airflow subtree](airflow/README.md): compose + DAG stubs; state in `var/tools/airflow/`.
- [Dagster subtree](dagster/README.md): config; state in `var/tools/dagster/`.
- [Prefect subtree](prefect/README.md): flows/config; state in `var/tools/prefect/`.
- [DolphinScheduler subtree](dolphinscheduler/README.md): config; state in `var/tools/dolphinscheduler/`.

### Data and Metadata

- [dbt subtree](dbt/README.md): config; state in `var/tools/dbt/`.
- [DataHub subtree](datahub/README.md): config; state in `var/tools/datahub/`.
- [Data map stack](data_map/README.md): state in `var/tools/data_map/`. See [tools/data_map/README.md](data_map/README.md)
  for scripts.

- [DolphinDB subtree](dolphindb/README.md): scripts; state in `var/tools/dolphindb/`.
- [Lineage subtree](lineage/README.md): utilities; state in `var/tools/lineage/`.

### Analytics and Observability

- [BI subtree](bi/README.md): Superset/Metabase stacks; state in `var/tools/bi/{superset,metabase}`.
- [Monitoring subtree](monitoring/README.md): monitoring stack; state in `var/tools/monitoring/`.

### Work-Tracking Coordination

- [YouTrack local stack](youtrack/README.md): local stack for agent team coordination; state in
  `var/tools/youtrack/`.

### Supporting Tooling

- [LikeC4 config](likec4/README.md): state in `var/tools/likec4/`.

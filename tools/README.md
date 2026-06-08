# Tools

Configuration-only home for local tool stacks (compose files and templates). Runtime state belongs
under `var/tools/<tool>/`.

Migration note (2026-03-17):

1. [Agentic toolchain stack](agentic/README.md) is converged to OpenSpec-only runtime.
1. New runtime additions should avoid introducing dependencies on deprecated compatibility
   components.
1. Migration authority:
   [bp-004 implementation program and residue erasure][planning-bp004-implementation].

---

## Rules

- Keep the tools tree config-only; never commit logs, DBs, or caches here.
- Route tool state to `var/tools/<tool>/` (compose mounts should follow this).
- Ensure `PYTHONPYCACHEPREFIX=var/cache/pycache` so bytecode does not land in the tools tree.
- If state appears under the tools tree, move it with
  [RUN-52](../docs/guides/reference/runbook-registry.md); remove caches with
  [RUN-51](../docs/guides/reference/runbook-registry.md).
- Compose naming convention: `name: di-effect-<stack>` for each compose file (stable Docker Desktop
  grouping, no cross-stack collision).
- Container naming convention: keep deterministic `container_name: di-effect-...` only when
  `di-effect docs ...` depend on direct `docker exec <container>` usage; otherwise prefer service
  names via `docker compose exec`.

---

## Env

- Tool stacks read from the local `.env.tools.local` override (copy from the tracked template
  [`.config/env/tools/.env.tools.example`](../.config/env/tools/.env.tools.example)).
- [`.config/env/tools/.env.tools.example`](../.config/env/tools/.env.tools.example) owns tracked
  tool env defaults and direct env keys: every tracked runtime key used by
  `tools/**/docker-compose*.yml|yaml`, package-owned container runtime commands, minimal container
  entrypoint projections, and direct env consumers such as
  [`tools/dbt/dbt_project.yml`](dbt/dbt_project.yml) / [`tools/dbt/profiles.yml`](dbt/profiles.yml)
  should be declared there.
- Compose paths, compose project names, and shared runtime image tags belong in
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults`][implementation-tool-stack-defaults].
  `justfile`, hooks, and launchers should read them from there instead of repeating literals.
- Do not inline defaults in governed tool configs (`${VAR:-default}` / `env_var('VAR', 'default')`).
  If a container needs a different runtime-only alias than the host default, inject that alias in
  compose explicitly instead of adding a second tracked default source.
- Container entrypoint projections should require env values that already live in
  `.env.tools.example` instead of redeclaring shell-side fallbacks.
- Keep `.env.tools.local` key order aligned via `di-effect repo check runtime tools-state --apply`.
- Start stacks with:

  ```bash
  di-effect tools stacks up <tool>
  ```

---

## Tool Stack Posture

- Canonical stack posture lives in
  [`.config/tooling/repo/tool_stack_registry.toml`][config-tool-stack-registry].
- `tier` answers whether a stack is `primary`, `extended`, or `exploratory`.
- `proof_lane` answers whether the repo treats that stack as `default`, `scheduled`, or `manual`
  proof.
- `default_enabled` distinguishes default-path stacks from opt-in surfaces.
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/tool_stack_drift.py`][implementation-tool-stack-drift]
  enforces that every [`tools/`](./) stack directory (`tools/<stack>/`) is declared and that posture
  semantics stay consistent.
- `scheduled` is intentionally unused until a stack has recurring proof wired into the repo's actual
  execution lanes; config presence alone is not enough.

---

## Unified Launcher

- List tracked operational surfaces: `di-effect tools stacks list`
- Inspect one stack: `di-effect tools stacks show <stack>`
- Start/stop/status common stacks through the canonical launcher:
  `di-effect tools stacks up <stack>` `di-effect tools stacks down <stack>`
  `di-effect tools stacks ps <stack>`
- Run arbitrary compose-backed actions through the registry surface:
  `di-effect tools stacks run agentic exec -- openspec openspec --version`
- Multi-variant stacks must select a variant explicitly:
  `di-effect tools stacks up bi --variant metabase`
- Specialized stacks keep their native semantics under the unified entrypoint: `autonomy` delegates
  to runtime managers, `mcp` delegates to `di-effect workspace mcp`, `likec4` delegates to
  `di-effect tools likec4`, and `dolphindb` delegates to package-owned helper commands.
- `just` wrappers mirror the same surface: `tool-stacks`, `tool-stack-show`, `tool-stack-command`,
  `tool-stack-run`, `tool-stack-up`, `tool-stack-down`, and `tool-stack-ps`.

---

## Layout

Layout order follows the same capability-domain order as
`di_effect_tooling.repo.env.contracts.TOOLS_ENV_SECTION_ORDER`: keep neighboring capabilities
adjacent.

### Runtime Foundations

- [Agentic toolchain stack](agentic/README.md): OpenSpec runtime stack; state in
  `var/tools/agentic/`.
- [Autonomy runtime](autonomy/README.md): Docker-only autonomy runtime stack (scheduler service +
  dev UX adapters); state in `var/tools/autonomy/`.
- [MCP tooling](mcp/README.md): generated MCP examples and install docs; tracked MCP configuration
  owners under [`.config/tooling/mcp/`](../.config/tooling/mcp/); runtime state in
  `var/tools/mcp/`.

### Shared Integrations

- [Integration subtree](integration/README.md): shared services (Postgres/MySQL/Redis/etc); state in
  `var/tools/integration/`.

### DAG / Scheduler Tools

- [Airflow subtree](airflow/README.md): compose + DAG stubs; state in `var/tools/airflow/`.
- [Dagster subtree](dagster/README.md): config; state in `var/tools/dagster/`.
- [Prefect subtree](prefect/README.md): flows/config; state in `var/tools/prefect/`.
- [DolphinScheduler subtree](dolphinscheduler/README.md): config; state in
  `var/tools/dolphinscheduler/`.

### Data and Metadata

- [dbt subtree](dbt/README.md): config; state in `var/tools/dbt/`.
- [DataHub subtree](datahub/README.md): config; state in `var/tools/datahub/`.
- [Data map stack](data_map/README.md): command surface is `di-effect tools data-map`; state in
  `var/tools/data_map/`.
- [DolphinDB subtree](dolphindb/README.md): command surface is
  `di-effect tools stacks run dolphindb bootstrap-admin`; state in `var/tools/dolphindb/`.
- [Lineage subtree](lineage/README.md): command surface is
  `di-effect tools lineage emit-openlineage`; state in `var/tools/lineage/`.

### Analytics and Observability

- [BI subtree](bi/README.md): Superset/Metabase stacks; state in `var/tools/bi/{superset,metabase}`.
- [Monitoring subtree](monitoring/README.md): monitoring stack; state in `var/tools/monitoring/`.

### Supporting Tooling

- [LikeC4 config](likec4/README.md): state in `var/tools/likec4/`.

[config-tool-stack-registry]: ../.config/tooling/repo/tool_stack_registry.toml
[implementation-tool-stack-defaults]: ../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py
[implementation-tool-stack-drift]: ../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/tool_stack_drift.py
[planning-bp004-implementation]: ../docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md

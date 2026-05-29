# Tools Runtime Env

Runtime env templates for tool stacks.

---

## Files

- [`.env.tools.example`](.env.tools.example): canonical template committed to git.
- `.env.tools.local`: local runtime overrides (gitignored, never commit).

---

## Mapping Contract

`tools` env uses strict 1:1 mapping between template and local file:

- Source of keys/order/comments: [`.env.tools.example`](.env.tools.example)
- Local realization: `.env.tools.local`
- Compose contract source of truth: every `${VAR}` referenced by the tool-stack compose surfaces
  indexed in [`tools/README.md`](../../../tools/README.md) (`tools/**/docker-compose*.yml|yaml`) and
  every direct env consumer key used by
  [`tools/dbt/dbt_project.yml`](../../../tools/dbt/dbt_project.yml) /
  [`tools/dbt/profiles.yml`](../../../tools/dbt/profiles.yml) must be declared in
- MCP template contract: every direct env placeholder referenced by
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`][config-mcp] and sibling
  `mcp*.json` files must also be declared in [`.env.tools.example`](.env.tools.example). Derived
  placeholders are limited to the documented MySQL/MSSQL render outputs owned by
  [`di_effect_tooling.mcp.runtime.configuration.config`][implementation-templates].
- Shared integration alignment: overlapping connection/auth defaults that also exist in
  [`.config/env/integration/.env.integration.example`](../integration/.env.integration.example) must
  stay identical, except documented network-address variants where tools run inside the compose
  network (`DI_EFFECT_IT_POSTGRES_DSN`, `DI_EFFECT_IT_MYSQL_HOST`, `DI_EFFECT_IT_MSSQL_DSN`,
  `DI_EFFECT_IT_REDIS_URL`, `DI_EFFECT_IT_KAFKA_BOOTSTRAP`, `DI_EFFECT_IT_RABBITMQ_URL`,
  `DI_EFFECT_IT_DOLPHINDB_URL`).
- Container adapter contract: package-owned `di-effect tools ...` runtime commands and minimal
  entrypoint projections may read tracked env keys directly, but they must not reintroduce
  `${VAR:-default}` for keys already declared in [`.env.tools.example`](.env.tools.example).
- Runtime alias contract: configs such as
  [`tools/lineage/marquez.yml`](../../../tools/lineage/marquez.yml) may consume container-only env
  names, but those aliases must be injected by the companion compose service instead of relying on
  inline defaults.
- Env-file pointer contract: work-tracking and cutover `*_ENV_FILE` keys in
  [`.env.tools.example`](.env.tools.example) must point to `.config/env/tools/.env.tools.local` so
  launchers and local overrides stay aligned.
- Code contract source of truth: Python code should import env path constants from
  [`di_effect_tooling.repo.env`][implementation-env] (for example `TOOLS_ENV_LOCAL_REL`,
  `TOOLS_ENV_EXAMPLE_REL`) instead of hard-coded `.config/env/...` strings.
- Workspace environment check: `di-effect env doctor --dry-run`

```bash
di-effect env doctor --dry-run
di-effect env apply --dry-run
di-effect env apply
```

The workspace environment commands keep local bootstrap checks on the public command plane. Preserve
local secret values in `.env.tools.local`, and update tracked key order or defaults in
[`.env.tools.example`](.env.tools.example).

- Canonical-username adoption: shared master usernames should stay aligned with the template
  defaults (`service` / `admin`) while local passwords remain untracked. When usernames change,
  recreate affected local roles or reset local state deliberately before the next restart.
- Default-value rule: do not use `${VAR:-default}` or `env_var('VAR', 'default')` in governed tool
  configs. Track defaults once in [`.env.tools.example`](.env.tools.example); use compose-only alias
  overrides when container runtime paths differ from host paths (for example dbt/lineage runtime
  internals).
- Published-port rule: if a compose service keeps a fixed container port, publish it via an env key
  (for example `*_HOST_PORT`) instead of a numeric literal in `ports:`.
- Endpoint rule: host-facing URLs in [`.env.tools.example`](.env.tools.example) must stay aligned
  with the canonical published-port keys they depend on (for example `AIRFLOW_API_BASE_URL`,
  `DI_EFFECT_OPENLINEAGE_URL`).

---

## Ordering

Template keys are grouped in this sequence for review/readability:

1. Runtime foundations (`Global Defaults`, `Autonomy`, `Agentic`, `MCP Shared Runtime`, `Temporal`)
1. Shared integration connections
1. DAG/scheduler tools (`Airflow`, `Dagster`, `Prefect`, `DolphinScheduler`)
1. Data/metadata tools (`DBT`, `DataHub`, `Data Map`, `Lineage`)
1. Analytics/observability (`Metabase`, `Superset`, `Monitoring`)
1. Work-tracking and cutover gates (`control_plane`, `GitLab` projection, stability/cutover gates)

defined in [`di_effect_tooling.repo.env`][implementation-env] (`TOOLS_ENV_SECTION_ORDER`).

---

## Portability Rules

- Do not commit machine-specific absolute paths (for example, user-profile absolute paths).
- Prefer `localhost` for host-published endpoints, service names for in-container addresses, and
  repo-relative artifact paths (`var/...`).
- Keep secrets as placeholders (`__SET_ME__`) in [`.env.tools.example`](.env.tools.example); set
  real values only in `.env.tools.local`.

---

## Key Families

Optional globals:

- `DI_EFFECT_DEFAULT_HOST`
- `DI_EFFECT_DEFAULT_BIND_HOST`
- `DI_EFFECT_DEFAULT_PORT`
- `DI_EFFECT_TOOLS_SERVICE_USER` / `DI_EFFECT_TOOLS_SERVICE_PASSWORD` for the default local
  service-account family rendered into Postgres/MySQL/RabbitMQ/DolphinDB/dbt/DataHub/Marquez keys
- `DI_EFFECT_TOOLS_ADMIN_USER` / `DI_EFFECT_TOOLS_ADMIN_PASSWORD` for the default local admin family
  rendered into Airflow/Superset/DolphinScheduler/Grafana plus local root-password aliases
- `AUTONOMY_*` for docker-first autonomy scheduler runtime tuning (`AUTONOMY_PROFILE`,
  `AUTONOMY_CYCLE_STAGE`, `AUTONOMY_VERIFY_MODE`, etc.).

MCP shared runtime defaults:

- `SKILLS_DIR`
- `MEMORY_DB_PATH`
- `DATABASE_URL`
- `REDIS_URL`
- `CONTEXT7_API_KEY`
- `GITHUB_PERSONAL_ACCESS_TOKEN`
- `MOTHERDUCK_TOKEN`

Canonical local-first work tracking does not require provider env keys:

- `control_plane` is repo-local and owns the default lifecycle path.

Required for adapter projection readiness (`gitlab`):

- `DI_EFFECT_GITLAB_URL`
- `DI_EFFECT_GITLAB_TOKEN`
- `DI_EFFECT_GITLAB_PROJECT_ID`

Optional work-tracking runtime tuning:

- `DI_EFFECT_GITLAB_TIMEOUT_SECONDS`

Work-tracking ops cycle keys use the policy-prefixed namespace only:

- Use `DI_EFFECT_POLICY_WORK_TRACKING_OPS_*`
- Historical `DI_EFFECT_WORK_TRACKING_OPS_*` keys are deprecated and rejected by config layout
  checks.

[config-mcp]: ../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json
[implementation-env]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/env/
[implementation-templates]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/payload/templates.py

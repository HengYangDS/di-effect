# Runtime Env Templates

Runtime `.env` templates for applications and integration stacks. Tool environments live under
[`.config/env/tools/`](tools/README.md).

---

## Role

- **Role**: Source templates for runtime envs.
- **Consumers**: integration stack + runtime tooling (never CI locks).

---

## Rules

- Runtime env templates must be `.env` files only.
- Do not place `pixi.toml`, `pixi.lock`, or other tooling manifests here; those belong under
  [`.config/tooling/README.md`](../tooling/README.md) (enforced by
- Every committed `.env.*.example` must have a matching untracked `.env.*.local`.
- For integration stack,
  [`.config/env/integration/.env.integration.example`](integration/.env.integration.example) owns
  the env template contract for
  [`tools/integration/docker-compose.integration.yml`][config-docker-compose-integration] variable
  references.
- For tools stack, [`.config/env/tools/.env.tools.example`](tools/.env.tools.example) owns the env
  template contract for the tool-stack compose surfaces indexed in
  [`tools/README.md`](../../tools/README.md)
  (`tools/**/docker-compose*.yml|yaml`) and direct env consumers such as
  [`tools/dbt/dbt_project.yml`](../../tools/dbt/dbt_project.yml) /
  [`tools/dbt/profiles.yml`](../../tools/dbt/profiles.yml).
- Shared integration keys that appear in both templates should keep the same defaults/placeholders.
  The only documented value variants are host-vs-container address-bearing keys where integration
  uses `localhost` host entrypoints and tools use container service names, such as
  `DI_EFFECT_IT_POSTGRES_DSN`, `DI_EFFECT_IT_MYSQL_HOST`, `DI_EFFECT_IT_MSSQL_DSN`,
  `DI_EFFECT_IT_REDIS_URL`, `DI_EFFECT_IT_KAFKA_BOOTSTRAP`, `DI_EFFECT_IT_RABBITMQ_URL`, and
  `DI_EFFECT_IT_DOLPHINDB_URL`.
- Runtime configs that consume container-only aliases (for example
  [`tools/lineage/marquez.yml`](../../tools/lineage/marquez.yml)) must receive those aliases from
  their companion compose service instead of embedding defaults.
- Python source files must reference runtime env paths via
  [`di_effect_tooling.repo.env`][implementation-env] constants (for example `TOOLS_ENV_LOCAL_REL`),
  not hard-coded path literals.
- Compose-published host ports must be env-governed. If a service keeps a fixed in-container port,
  track the published port separately (for example `*_HOST_PORT`) instead of hard-coding `1234:1234`
  in compose.

---

## Notes

- Optional globals supported by tools/examples: `DI_EFFECT_DEFAULT_HOST`,
  `DI_EFFECT_DEFAULT_BIND_HOST`, `DI_EFFECT_DEFAULT_PORT`.
- `DI_EFFECT_DEFAULT_HOST` defaults to `localhost` for host-published client connections.
- `DI_EFFECT_DEFAULT_BIND_HOST` defaults to `0.0.0.0` for service bind/listen endpoints.

---

## Files

1. Integration template:
   [`.config/env/integration/.env.integration.example`](integration/.env.integration.example) ->
   local override: `.config/env/integration/.env.integration.local`
1. Integration notes: [`.config/env/integration/README.md`](integration/README.md)
1. Tools template: [`.config/env/tools/.env.tools.example`](tools/.env.tools.example) -> local
   override: `.config/env/tools/.env.tools.local`
1. Tools notes: [`.config/env/tools/README.md`](tools/README.md)

Local files are ignored by git and should be created per developer machine only.

[config-docker-compose-integration]: ../../tools/integration/docker-compose.integration.yml
[implementation-env]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/env/

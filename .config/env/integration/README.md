# Integration Runtime Env

Runtime env template for the integration stack.

---

## Files

- [`.env.integration.example`](.env.integration.example): canonical template committed to git.
- `.env.integration.local`: local overrides (gitignored, never commit).

Keep [`.env.integration.example`](.env.integration.example) platform-neutral: no machine-specific
absolute paths or developer-local secrets.

---

## Mapping Contract

- Source of keys/order/comments: [`.env.integration.example`](.env.integration.example).
- Local realization: `.env.integration.local`.
- Runtime loading contract: integration entrypoints load the tracked
  [`.env.integration.example`](.env.integration.example) defaults first and then overlay
  `.env.integration.local`, so the local file may stay sparse and only declare machine-specific
  overrides.
- Compose contract source of truth: every `${VAR}` referenced by
  [`tools/integration/docker-compose.integration.yml`][config-docker-compose-integration] must be
  declared in [`.env.integration.example`](.env.integration.example) (enforced by
- Shared integration keys that also exist in
  [`.config/env/tools/.env.tools.example`](../tools/.env.tools.example) must keep the same
  defaults/placeholders, except documented network-address variants where tools use in-container
  service names but integration uses `localhost` host entrypoints (`DI_EFFECT_IT_POSTGRES_DSN`,
  `DI_EFFECT_IT_MYSQL_HOST`, `DI_EFFECT_IT_MSSQL_DSN`, `DI_EFFECT_IT_REDIS_URL`,
  `DI_EFFECT_IT_KAFKA_BOOTSTRAP`, `DI_EFFECT_IT_RABBITMQ_URL`, `DI_EFFECT_IT_DOLPHINDB_URL`).
- Code contract source of truth: Python code should import integration env path constants from
  [`di_effect_tooling.repo.env`][implementation-env] (for example `INTEGRATION_ENV_LOCAL_REL`,
  `INTEGRATION_ENV_EXAMPLE_REL`) instead of hard-coded `.config/env/...` strings.
- Published-port rule: integration compose host ports must be env-governed from
  [`.env.integration.example`](.env.integration.example), and address-bearing DSNs/URLs must keep
  their ports aligned with the corresponding `*_PORT` keys.

[config-docker-compose-integration]: ../../../tools/integration/docker-compose.integration.yml
[implementation-env]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/env/

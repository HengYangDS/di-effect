# Integration Runtime Env

Runtime env template for the integration stack.

## Files

- `.env.integration.example`: canonical template committed to git.
- `.env.integration.local`: local overrides (gitignored, never commit).

Keep `.env.integration.example` platform-neutral: no machine-specific absolute paths or
developer-local secrets.

## Mapping Contract

- Source of keys/order/comments: `.env.integration.example`.
- Local realization: `.env.integration.local`.
- Compose contract source of truth: every `${VAR}` referenced by
  `tools/integration/docker-compose.integration.yml` must be declared in
  `.env.integration.example` (enforced by `python -m scripts.checks.check_config_layout`).
- Code contract source of truth: Python code should import integration env path constants from
  `di_effect_tooling.repo.env` (for example `INTEGRATION_ENV_LOCAL_REL`,
  `INTEGRATION_ENV_EXAMPLE_REL`) instead of hard-coded `.config/env/...` strings.

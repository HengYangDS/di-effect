# Runtime Env Templates

This folder stores runtime env templates (app/integration runtime). Tooling envs live under
`.config/tooling/`.

Rules

- Runtime env templates must be `.env` files only. `environment.yml` is not allowed here (enforced
  by `scripts.checks.check_config_layout`).

Files

- Integration template: `.config/env/integration/.env.integration.example` (copy to
  `.config/env/integration/.env.integration.local`).
- Integration notes: `.config/env/integration/README.md`.

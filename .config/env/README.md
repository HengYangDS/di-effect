# Runtime Env Templates

Runtime `.env` templates for applications and integration stacks. Tooling environments live under
`.config/tooling/`.

## Role

- **Role**: Source templates for runtime envs.
- **Consumers**: integration stack + runtime tooling (never CI locks).

---

## Rules

- Runtime env templates must be `.env` files only.
- Do not place `environment.yml` or other tooling manifests here (enforced by
  `scripts.checks.check_config_layout`).

---

## Files

- Integration template: `.config/env/integration/.env.integration.example` (copy to
  `.config/env/integration/.env.integration.local`).
- Integration notes: `.config/env/integration/README.md`.

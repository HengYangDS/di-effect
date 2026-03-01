# Runtime Env Templates

Runtime `.env` templates for applications and integration stacks. Tool environments live under
`.config/env/tools/`.

## Role

- **Role**: Source templates for runtime envs.
- **Consumers**: integration stack + runtime tooling (never CI locks).

---

## Rules

- Runtime env templates must be `.env` files only.
- Do not place `environment.yml` or other tooling manifests here (enforced by
  `scripts.checks.check_config_layout`).

---

## Notes

- Optional globals supported by tools/examples: `DI_EFFECT_DEFAULT_HOST`,
  `DI_EFFECT_DEFAULT_BIND_HOST`, `DI_EFFECT_DEFAULT_PORT`.

---

## Files

- Integration template: `.config/env/integration/.env.integration.example` (copy to
  `.config/env/integration/.env.integration.local`).
- Integration notes: `.config/env/integration/README.md`.
- Tools template: `.config/env/tools/.env.tools.example` (copy to
  `.config/env/tools/.env.tools.local`).
- Tools notes: `.config/env/tools/README.md`.

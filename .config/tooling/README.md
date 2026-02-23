# Tooling Envs

Developer tooling environment manifests (not runtime `.env` templates).

---

## Rules

- Tooling env manifests (for example, Conda `environment.yml`) live here.
- Runtime `.env` templates must stay in `.config/env/`.

---

## Files

- Conda base dev env: `.config/tooling/conda/environment.yml` (ENV-01).
- Optional deps (pydantic split and pydantic2 profiles) are installed after env creation.

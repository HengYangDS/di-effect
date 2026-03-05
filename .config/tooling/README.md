# Tooling Envs

Developer tooling environment manifests (not runtime `.env` templates).

## Role

- **Role**: Source manifests for local dev tooling.
- **Consumers**: ENV-01 + bootstrap tooling.

---

## Rules

- Tooling env manifests (for example, Conda `environment.yml`) live here.
- Runtime `.env` templates must stay in `.config/env/`.

---

## Files

- Conda base dev env: `.config/tooling/conda/environment.yml` (ENV-01).
- MCP runtime overrides: `.config/tooling/mcp/runtime.toml`.
- Repo layout overrides: `.config/tooling/repo/layout.toml`.
- Format exception registry: `.config/tooling/repo/format_exceptions.toml`.
- Owner mapping registry: `.config/tooling/repo/owners.toml`.
- Autonomous learning config (SSOT): `.config/tooling/automation/learning.toml`.
- Optional deps (pydantic split and pydantic2 profiles) are installed after env creation.

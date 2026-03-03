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
- Autonomous learning allowlist: `.config/tooling/automation/learning_allowlist.txt`.
- Autonomous learning source set: `.config/tooling/automation/learning_sources.txt`.
- Optional deps (pydantic split and pydantic2 profiles) are installed after env creation.

# Quick Start

- **Last Updated**: 2026-02-28

This file is intentionally brief. The canonical, maintained quick start lives in SSOT to prevent
content drift.

## Canonical Entry Points

- [Getting Started](GETTING_STARTED.md)
- [SSOT Quick Start](ssot/core/00/01_QUICK_START.md)
- [Runbook Registry](ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
- [Environment Setup Runbooks](ssot/guides/reference/runbooks/01_ENVIRONMENT_SETUP.md)
- [Basic Usage](ssot/guides/usage/04_BASIC_USAGE.md)

---

## Tool Stack Env

- Copy `.config/env/tools/.env.tools.example` to `.config/env/tools/.env.tools.local`.

- Start stacks with:

  ```bash
  docker compose --env-file .config/env/tools/.env.tools.local -f tools/<tool>/docker-compose.<tool>.yml up
  ```

- Notes: `tools/README.md`, `.config/env/tools/README.md`.

---

## Why This File Is Short

The repository uses SSOT as the single source of truth. Keeping only a portal here avoids
maintaining duplicate instructions.

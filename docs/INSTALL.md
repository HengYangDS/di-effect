# Installation

- **Last Updated**: 2026-02-28

This file is a portal. Canonical installation and environment setup lives in SSOT runbooks.

## Canonical Entry Points

- [Getting Started](GETTING_STARTED.md)
- [Environment Setup Runbooks](ssot/guides/reference/runbooks/01_ENVIRONMENT_SETUP.md)
- [Runbook Registry](ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
- [SSOT Quick Start](ssot/core/00/01_QUICK_START.md)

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

SSOT runbooks are maintained alongside the tooling and are the authoritative source for installation
steps.

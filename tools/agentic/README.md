# Agentic Toolchain Stack

Docker-first runtime stack for OpenSpec, TaskMaster AI, SpecKitty, and optional SpecFact/GSD
adapter execution.

## Compose Stack

- Compose file: `tools/agentic/docker-compose.agentic-tools.yml`
- Build source: `tools/agentic/Dockerfile`
- Tool images:
  - `di-effect-agentic-openspec:local`
  - `di-effect-agentic-taskmaster:local`
  - `di-effect-agentic-speckitty:local`
  - `di-effect-agentic-specfact:local`
  - `di-effect-agentic-gsd:local`
- Services:
  - `openspec`
  - `taskmaster`
  - `speckitty`
  - `specfact` (optional, controlled by environment)
  - `gsd` (optional, controlled by environment)

---

## Start and Verify

```bash
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml up -d --build
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml ps
```

```bash
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec openspec openspec --version
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec taskmaster task-master --version
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec speckitty spec-kitty --version
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec specfact specfact --version
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec gsd gsd --version
```

---

## SpecKitty Dashboard

- The dashboard is exposed through the `speckitty` service port mapping.
- Enable autostart with:
  - `DI_EFFECT_AGENTIC_SPECKITTY_DASHBOARD_ENABLED=true`
  - `DI_EFFECT_AGENTIC_SPECKITTY_DASHBOARD_PORT=3323` (or another free port)
- `socat` bridge forwards host traffic to the loopback-only SpecKitty dashboard listener.
- Optional internal bridge port override: `DI_EFFECT_AGENTIC_SPECKITTY_PROXY_PORT=43323`.
- Dashboard workspace is isolated at `var/tools/speckitty-dashboard/` and does not require
  `.kittify/` in repository root.
- URL after startup: `http://localhost:${DI_EFFECT_AGENTIC_SPECKITTY_DASHBOARD_PORT}`.

---

## SpecFact Adapter Mode

- `specfact` is not installed by default.
- To enable, set `DI_EFFECT_SPECFACT_PIP_REF` in `.config/env/tools/.env.tools.local` to a valid
  pip-installable reference (for example private Git URL, wheel URL, or internal package index
  reference).
- Set `DI_EFFECT_SPECFACT_REQUIRED=true` to fail healthcheck when `specfact` is not available.

---

## GSD Adapter Mode

- `gsd` is not installed by default.
- To enable, set `DI_EFFECT_GSD_PIP_REF` in `.config/env/tools/.env.tools.local` to a valid
  pip-installable reference (private Git URL, wheel URL, or internal package index reference).
- Set `DI_EFFECT_GSD_REQUIRED=true` to fail healthcheck when `gsd` is not available.

---

## Environment Variables

- `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` (default: `1.2.0`)
- `DI_EFFECT_AGENTIC_TASKMASTER_VERSION` (default: `0.43.0`)
- `DI_EFFECT_AGENTIC_SPEC_KITTY_VERSION` (default: `1.0.3`)
- `DI_EFFECT_SPECFACT_PIP_REF` (default: empty)
- `DI_EFFECT_SPECFACT_REQUIRED` (default: `false`)
- `DI_EFFECT_GSD_PIP_REF` (default: empty)
- `DI_EFFECT_GSD_REQUIRED` (default: `false`)
- `DI_EFFECT_AGENTIC_SPECKITTY_DASHBOARD_ENABLED` (default: `false`)
- `DI_EFFECT_AGENTIC_SPECKITTY_DASHBOARD_PORT` (default: `3323`)
- `DI_EFFECT_AGENTIC_SPECKITTY_PROXY_PORT` (default: `43323`)

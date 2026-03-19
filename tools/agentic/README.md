# Agentic Toolchain Stack

Docker-first runtime stack for OpenSpec and optional SpecFact adapter execution.

## Compose Stack

- Compose file: `tools/agentic/docker-compose.agentic-tools.yml`
- Build source: `tools/agentic/Dockerfile`
- Tool images:
  - `di-effect-agentic-openspec:local`
  - `di-effect-agentic-specfact:local`
- Services:
  - `openspec`
  - `specfact` (optional, controlled by environment)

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
  -f tools/agentic/docker-compose.agentic-tools.yml exec specfact specfact --version
```

---

## SpecFact Adapter Mode

- `specfact` is not installed by default.
- To enable, set `DI_EFFECT_SPECFACT_PIP_REF` in `.config/env/tools/.env.tools.local` to a valid
  pip-installable reference (for example private Git URL, wheel URL, or internal package index
  reference).
- Set `DI_EFFECT_SPECFACT_REQUIRED=true` to fail healthcheck when `specfact` is not available.

---

## Environment Variables

- `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` (default: `1.2.0`)
- `DI_EFFECT_SPECFACT_PIP_REF` (default: empty)
- `DI_EFFECT_SPECFACT_REQUIRED` (default: `false`)

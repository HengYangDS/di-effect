# Agentic Toolchain Stack

Docker-first runtime stack for OpenSpec execution.

---

## Compose Stack

- Compose file: `tools/agentic/docker-compose.agentic-tools.yml`
- Build source: `tools/agentic/Dockerfile`
- Tool images:
  - `di-effect-agentic-openspec:local`
- Services:
  - `openspec`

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
```

---

## Environment Variables

- Canonical env defaults live in `.config/env/tools/.env.tools.example`.
- Agentic runtime version key: `DI_EFFECT_AGENTIC_OPENSPEC_VERSION`

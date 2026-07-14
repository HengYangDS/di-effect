# Agentic Toolchain Stack

Docker-first runtime stack for OpenSpec execution.

---

## Compose Stack

- Compose file: [`tools/agentic/docker-compose.agentic-tools.yml`](docker-compose.agentic-tools.yml)
- Build implementation: [`tools/agentic/Dockerfile`](Dockerfile)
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

```bash
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec openspec openspec schema validate di-effect-spec-driven
docker compose --env-file .config/env/tools/.env.tools.local \
  -f tools/agentic/docker-compose.agentic-tools.yml exec openspec di-effect repo openspec check container-mcp-smoke --service openspec
```

The container packages CLI and probe execution. It does not, by itself, claim a remote MCP
transport. The repository `openspec` MCP server remains a local stdio bridge over the CLI.

---

## Environment Variables

- Canonical env defaults live in
  [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example).
- Agentic runtime version key: `DI_EFFECT_AGENTIC_OPENSPEC_VERSION=1.6.0`

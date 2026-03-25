# YouTrack Local Stack

Purpose: run a local YouTrack Server instance for role-based multi-agent coordination through MCP.

---

## Files

- Compose file:
  [`tools/youtrack/docker-compose.youtrack.yml`](docker-compose.youtrack.yml)
- Runtime state:
  `var/tools/youtrack/{data,conf,logs,backups}`

---

## Start

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/youtrack/docker-compose.youtrack.yml up -d
```

UI endpoint:
`http://localhost:<DI_EFFECT_YOUTRACK_PORT from .config/env/tools/.env.tools.local>`

OAuth discovery endpoint (required by `mcp-remote` during MCP auth negotiation):
`http://localhost:<DI_EFFECT_YOUTRACK_OAUTH_PORT from .config/env/tools/.env.tools.local>/hub`

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/youtrack/docker-compose.youtrack.yml down
```

---

## MCP Wiring

1. Create a permanent token in YouTrack (Hub token).
1. Export:
   `YOUTRACK_MCP_URL=<value from .config/env/tools/.env.tools.local>`
1. Export:
   `YOUTRACK_MCP_AUTH_HEADER=Bearer <token>`
1. Install profile:
   `python -m di_effect_tooling.mcp install --profile agentic-team`
1. Validate:
   `python -m di_effect_tooling.mcp gate --profile agentic-team --stage plan --strict`

---

## Notes

- Keep this stack local-first for personal development and virtual team simulation.
- For production collaboration, point `YOUTRACK_MCP_URL` to your managed YouTrack endpoint and keep
  token scope minimal.

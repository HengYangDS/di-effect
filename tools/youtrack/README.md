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
python -m di_effect_tooling.tools.stacks up youtrack
```

UI endpoint:
`http://localhost:<DI_EFFECT_YOUTRACK_PORT from .config/env/tools/.env.tools.local>`

Hub discovery endpoint (used by `mcp-remote` during MCP auth negotiation):
`http://localhost:<DI_EFFECT_YOUTRACK_PORT from .config/env/tools/.env.tools.local>/hub`

MCP endpoint:
`http://localhost:<DI_EFFECT_YOUTRACK_PORT from .config/env/tools/.env.tools.local>/mcp`

---

## Stop

```bash
docker compose --env-file .config/env/tools/.env.tools.local -f tools/youtrack/docker-compose.youtrack.yml down
python -m di_effect_tooling.tools.stacks down youtrack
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

## Admin Recovery

When the local Hub admin login drifts into duplicate aliases or the password is unknown, use the
cross-platform recovery entrypoint instead of editing runtime state by hand.

1. Set `DI_EFFECT_YOUTRACK_ADMIN_PASSWORD` in the local tools env override file
   `.config/env/tools/.env.tools.local` (create it next to
   [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example)),
   or pass `--password` directly.
1. Inspect planned actions:
   `python -m scripts.run.run_youtrack_admin_recovery`
1. Apply the canonical login repair:
   `python -m scripts.run.run_youtrack_admin_recovery --apply`
1. Use the higher-level runtime-manager wrapper when you want the same flow through tool-stack
   operations:
   `python -m di_effect_tooling.tools.stacks run youtrack doctor`
   `python -m di_effect_tooling.tools.stacks run youtrack recover`

The command targets the canonical `admin` login by default, verifies the requested password when
the runtime is already healthy, and on apply will prune extra Hub login/email details so only the
canonical login remains.

---

## Notes

- Keep this stack local-first for personal development and virtual team simulation.
- The generated YouTrack MCP bridge passes `--allow-http` so trusted local Docker hostnames such as
  `host.docker.internal` can reach repo-local HTTP runtimes from containerized runners. Keep those
  HTTP endpoints confined to trusted local networks.
- For production collaboration, point `YOUTRACK_MCP_URL` to your managed YouTrack endpoint and keep
  token scope minimal.
- The canonical local host binding is now a single `DI_EFFECT_YOUTRACK_PORT` and the tracked
  local default is `8080`. Historical local state that was initialized against a different port can
  keep emitting stale Hub base URLs (for example `127.0.0.1:8080/hub` after a prior `8081`
  setup). If MCP auth resolves to the wrong Hub URL, reset or migrate the persisted runtime state
  under `var/tools/youtrack/{conf,data}` before re-running the stack.

# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and DECP-2 coordination.

## Layout

- Template config (placeholders for repo root + Python).
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`.
- Shared overlay config for common tools.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`.
- Docs segment overlay.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json`.
- Memory-base segment overlay.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json`.
- Memory segment overlay.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json`.
- Skills segment overlay.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json`.
- YouTrack segment overlay.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json`.
- GitLab-first shared overlay profile.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`.
- Data-platform shared overlay profile.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json`.
- Generated MCP JSON examples (derived from pkgdata SSOT via sync script).
  Path: `tools/mcp/mcp*.example.json`.
  Includes `mcp.example.json` (base template), `mcp.shared.example.json` (shared overlay),
  and all segment/profile overlay examples.
- Default MCP runtime requirements.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml`.
- Repo overrides (server names + repo package list).
  Path: `.config/tooling/mcp/runtime.toml`.
- MCP runtime + servers live under `di_effect_tooling.mcp` (package code).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- `memory-local` defaults `MEMORY_DB_PATH` to
  `var/tools/mcp/memory/memory.db` when no environment override is provided.
- Profiles that include `mcp.memory.shared.json` (`docs-memory`, `agentic-memory`,
  `agentic-team`) require both `DATABASE_URL` and `REDIS_URL` to be set before
  `install`, `render`, `smoke`, and `check_mcp_render_contract`.
- `python -m di_effect_tooling.mcp install` now fails fast if rendered MCP payloads still contain
  unresolved `${...}` placeholders.
- Root-memory self-heal:
  `python -m scripts.maintenance.heal_mcp_memory_root_pollution`
  (moves root pollution files into `var/tools/mcp/memory/` and logs event JSONL).
- Memory process cleanup:
  `python -m scripts.ops.cleanup_mcp_memory_processes --dry-run`
  (drop `--dry-run` to terminate `memory-mcp`/`mcp-server-memory` processes).
- Rendered-contract check (CI-friendly):
  `python -m scripts.checks.check_mcp_render_contract`
- Create a local venv and register servers:
  `python -m di_effect_tooling.mcp install` (Junie + `~/.ai`).
- Validate MCP servers; logs are written under `var/tools/mcp/smoke/`:
  `python -m di_effect_tooling.mcp smoke`.
- Render a merged config:
  `python -m di_effect_tooling.mcp render --output <path>`.
- Quick diagnostics:
  `python -m di_effect_tooling.mcp paths` or `python -m di_effect_tooling.mcp list`.
- Preflight diagnostics (runtime, executables, client paths):
  `python -m di_effect_tooling.mcp doctor --json`.
- CI-style strict preflight (treat optional checks as required):
  `python -m di_effect_tooling.mcp doctor --strict --json`.
- Stage gate check (required MCP servers for agent workflow stage):
  `python -m di_effect_tooling.mcp gate --profile agentic-memory --stage plan --json`.
- Inspector + contract check (CI-friendly):
  `python -m scripts.run.run_mcp_inspector --strict --smoke --profile docs-memory`.
- Agentic memory + skills contract check:
  `python -m scripts.run.run_mcp_inspector --strict --profile agentic-memory --no-smoke`.
- Install + validate in one flow:
  `python -m di_effect_tooling.mcp install`, then
  `python -m di_effect_tooling.mcp smoke --use-ai-config` (repeat with `--use-junie-config`).
- Shared overlay lives at
  `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json` and is merged
  unless `--skip-shared` is set.
- Shared tool versions are pinned in the packaged overlay for reproducible installs.
- Keep `tools/mcp/mcp*.example.json` in sync from SSOT:
  `python scripts/sync/sync_mcp_examples.py --check`
  (write mode: `python scripts/sync/sync_mcp_examples.py`).
- Targeted or first-run validation:
  `--servers di-effect-ssot,di-effect-runbook` or `--ensure-venv`.
- Validate installed configs:
  `--use-ai-config` or `--use-junie-config`.
- Agentic profile aliases:
  `agentic-core` -> `default`,
  `agentic-verify` -> `data-platform`.
- Agentic memory profile (C option) is now a canonical profile:
  `agentic-memory` -> `shared + docs + memory + skills` segments.
- Agentic team profile (YouTrack-aware) is a canonical profile:
  `agentic-team` -> `shared + docs + memory + skills + youtrack` segments.

---

## Gate Guardrail

Use `gate` before each agentic stage to ensure the MCP set required by that stage/profile
is actually present in the merged config.

- Command:
  `python -m di_effect_tooling.mcp gate --profile <profile> --stage <plan|edit|validate|release>`
- Strict endpoint checks:
  `python -m di_effect_tooling.mcp gate --profile agentic-memory --stage edit --strict`
- Add extra required servers for a specific workflow:
  `python -m di_effect_tooling.mcp gate --profile data-platform --stage validate --require-servers fetch`
- Gate events are appended to:
  `var/tools/mcp/events.jsonl`
  (override with `--event-log-path`, disable with `--no-event-log`).

Default stage requirements:

- `plan`:
  `di-effect-ssot`, `di-effect-runbook`
- `edit`:
  `di-effect-ssot`, `filesystem`
- `validate`:
  `di-effect-ssot`, `di-effect-agents`
- `release`:
  `di-effect-agents`, `di-effect-runbook`

Profile stage additions:

- `docs-memory`:
  `plan/edit` add `context7`, `docs-mcp-server`, `memory`
- `agentic-memory`:
  `plan` add `context7`, `docs-mcp-server`, `memory`, `local-skills`, `skills-search`;
  `edit` add `context7`, `memory`, `local-skills`;
  `validate` add `memory-local`
- `agentic-team`:
  `plan` add `context7`, `docs-mcp-server`, `memory`, `local-skills`, `skills-search`, `youtrack`;
  `edit` add `context7`, `memory`, `local-skills`, `youtrack`;
  `validate` add `memory-local`, `youtrack`;
  `release` add `youtrack`
- `data-platform`:
  `validate` add `mysql`, `mssql-reader`, `duckdb`
- `gitlab-first`:
  `plan/release` add `gitlab`

---

## Profile Composition

- `default`:
  `shared + memory-base`
- `agentic-core` (alias):
  `default`
- `gitlab-first`:
  `gitlab`
- `docs-memory`:
  `shared + docs + memory-base + memory`
- `agentic-memory`:
  `shared + docs + memory-base + memory + skills`
- `agentic-team`:
  `shared + docs + memory-base + memory + skills + youtrack`
- `data-platform`:
  `shared + memory-base + data-platform`
- `agentic-verify` (alias):
  `data-platform`

---

## GitLab-First Overlay (Optional)

For repos hosted on GitLab, prefer a GitLab MCP overlay instead of relying on GitHub tools.

- Example overlay file:
  `tools/mcp/mcp.gitlab.shared.example.json`
- The example uses `mcp-remote` for broad client compatibility.
- Replace the GitLab URL with your instance endpoint when needed:
  `https://<your-gitlab-host>/api/v4/mcp`

Use the built-in GitLab-first profile:

`python -m di_effect_tooling.mcp install --profile gitlab-first`

Or use the example overlay file directly:

`python -m di_effect_tooling.mcp install --shared-config tools/mcp/mcp.gitlab.shared.example.json --skip-shared`

---

## Docs + Memory Legacy Overlay (Optional)

For compatibility with existing combined overlays, you can still use docs+memory in one file.
New setups should prefer segment-based composition via `agentic-memory`.
The legacy combined example is generated from docs+memory segments by:
`python scripts/sync/sync_mcp_examples.py`.

- Example overlay file:
  `tools/mcp/mcp.docs-memory.shared.example.json`
- Includes:
  `context7` for version-aware library docs,
  `docs-mcp-server` (SSE endpoint) for local grounded docs,
  `mcp-ai-memory` for semantic memory retrieval across sessions,
  `memory-lite` fallback based on `@modelcontextprotocol/server-memory`,
  `memory-local` based on `@j0hanz/memory-mcp`.

Use the built-in docs+memory profile (recommended):

`python -m di_effect_tooling.mcp install --profile docs-memory`

Or use the example overlay file directly:

`python -m di_effect_tooling.mcp install --shared-config`
`tools/mcp/mcp.docs-memory.shared.example.json --skip-shared`

---

## Agentic Memory + Skills (C)

For agentic coding workflows that require semantic memory plus skills discovery/execution:

- Use the built-in profile:
  `python -m di_effect_tooling.mcp install --profile agentic-memory`
- Segment examples:
  `tools/mcp/mcp.docs.shared.example.json`,
  `tools/mcp/mcp.memory-base.shared.example.json`,
  `tools/mcp/mcp.memory.shared.example.json`,
  `tools/mcp/mcp.skills.shared.example.json`
- Includes:
  `context7`,
  `docs-mcp-server`,
  `memory` (`mcp-ai-memory`),
  `memory-local` (`@j0hanz/memory-mcp`),
  `memory-lite` fallback,
  `local-skills` (`local-skills-mcp`),
  `skills-search` (read-only registry discovery endpoint).
- `local-skills` uses `SKILLS_DIR`; default render target is `<repo>/skills`.
  Set environment variable `SKILLS_DIR` to override.
- `memory` (`mcp-ai-memory`) requires:
  `DATABASE_URL` and `REDIS_URL`.

---

## Agentic Team (YouTrack)

For role-oriented multi-agent workflows that need issue lifecycle control in YouTrack:

- Use the built-in profile:
  `python -m di_effect_tooling.mcp install --profile agentic-team`
- Segment example:
  `tools/mcp/mcp.youtrack.shared.example.json`
- Includes all `agentic-memory` servers plus:
  `youtrack` (remote bridge via `mcp-remote`).
- Set environment variables before install/smoke:
  `YOUTRACK_MCP_URL` (for example `http://127.0.0.1:8081/api/mcp`) and
  `YOUTRACK_MCP_AUTH_HEADER` (for example `Bearer <token>`).

---

## Data-Platform Overlay (Optional)

For development, test, and verification flows that need live database checks, use the data-platform
overlay.

- Example overlay file:
  `tools/mcp/mcp.data-platform.shared.example.json`
- Includes:
  `mysql` (read-only schema/query tools),
  `mssql-reader` (read-only SQL Server tools),
  `duckdb` (DuckDB/MotherDuck local analytics tools).

Use the built-in data-platform profile:

`python -m di_effect_tooling.mcp install --profile data-platform`

`agentic-verify` is an alias of `data-platform`:

`python -m di_effect_tooling.mcp install --profile agentic-verify`

Or use the example overlay file directly:

`python -m di_effect_tooling.mcp install --shared-config`
`tools/mcp/mcp.data-platform.shared.example.json --skip-shared`

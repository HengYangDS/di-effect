# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and agent coordination.

---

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
  These example files use platform-neutral placeholder tokens (for example `<REPO_ROOT>`,
  `<MCP_PYTHON_EXECUTABLE>`) and must not contain machine-specific absolute paths.
- Default MCP runtime requirements.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml`.
- Repo overrides (server names + repo package list).
  Path: `.config/tooling/mcp/runtime.toml`.
- MCP assembly SSOT (capabilities/providers/components/profiles/gates).
  Path: `.config/tooling/mcp/assembly.toml`.
  Includes `schema_version` for strict parser compatibility.
- MCP runtime + servers live under `di_effect_tooling.mcp` (package code).
- Native spec toolchain MCP server:
  `openspec` (`openspec`, `spec_bridge_status`, `spec_toolchain_probe`).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- `memory-local` defaults `MEMORY_DB_PATH` to
  `var/tools/mcp/memory/memory.db` when no environment override is provided.
- Direct MCP env knobs (`SKILLS_DIR`, `MEMORY_DB_PATH`, `DATABASE_URL`, `REDIS_URL`,
  `CONTEXT7_API_KEY`, `GITHUB_PERSONAL_ACCESS_TOKEN`, `MOTHERDUCK_TOKEN`,
  `YOUTRACK_MCP_URL`, `YOUTRACK_MCP_AUTH_HEADER`) belong in the tracked tools env SSOT
  (`.config/env/tools/.env.tools.example`) and local override
  (`.config/env/tools/.env.tools.local`), not in hand-edited example JSON.
- `data-platform` overlay resolves MySQL/MSSQL/DuckDB values from the tracked tools env SSOT
  (`.config/env/tools/.env.tools.example`) and local override
  (`.config/env/tools/.env.tools.local`); do not maintain a parallel `MYSQL_*` / `MSSQL_*`
  variable set in git.
- Any resolved profile that includes `mcp.memory.shared.json` requires both
  `DATABASE_URL` and `REDIS_URL` to be set before `install`, `render`, `smoke`,
  and `check_mcp_render_contract`.
  Check one profile with:
  `python -m di_effect_tooling.mcp explain-profile --profile <name> --json`.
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
- Refresh AI Assistant slash command surface after install:
  `python -m di_effect_tooling.mcp smoke --use-ai-config`.
- Chat slash usage:
  in Codex chat, use `/mcp` and then pick `openspec.openspec`
  (some builds do not expose per-tool slash commands like `/openspec` directly).
- If slash commands for spec tools are missing, verify MCP payload includes
  `openspec` and reconnect/restart IDE.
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
  `python -m di_effect_tooling.mcp gate --profile <profile> --stage <stage> --json`.
- Profile composition explainer (resolved providers/components/gates):
  `python -m di_effect_tooling.mcp explain-profile --profile agentic-memory --json`.
- Assembly schema/integrity validator:
  `python -m di_effect_tooling.mcp validate-assembly --json`.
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
- Agentic aliases and canonical profile set are assembly-driven.
  Inspect via `python -m di_effect_tooling.mcp validate-assembly --json`.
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

All stage requirements and profile-specific additions/removals are config-driven from:
`.config/tooling/mcp/assembly.toml`.

To inspect resolved requirements for one profile:

`python -m di_effect_tooling.mcp explain-profile --profile <profile> --json`

To validate assembly integrity (schema, references, resources, env checks):

`python -m di_effect_tooling.mcp validate-assembly --json`

---

## Profile Composition

Profile composition is now fully driven by `.config/tooling/mcp/assembly.toml`.
That file defines:

- Capability axes (`foundation/docs/memory/skills/work_tracking/data_platform`)
- Providers per capability (including explicit `none` providers)
- Components and explicit server override ownership
- Canonical profiles + aliases
- Stage-gate requirements (base + provider-derived + profile edits)

Use:

`python -m di_effect_tooling.mcp explain-profile --profile <name>`

to view the concrete resolved provider/component/gate graph for any profile.

---

## GitLab Overlay (Optional)

For repos hosted on GitLab, prefer a GitLab MCP overlay instead of relying on GitHub tools.

- Example overlay file:
  `tools/mcp/mcp.gitlab.shared.example.json`
- The example uses `mcp-remote` for broad client compatibility.
- `GITHUB_PERSONAL_ACCESS_TOKEN` is sourced from `.config/env/tools/.env.tools.local`.
- Replace the GitLab URL with your instance endpoint when needed:
  `https://<your-gitlab-host>/api/v4/mcp`

Use the built-in GitLab profile:

`python -m di_effect_tooling.mcp install --profile agentic-team-gitlab`

Legacy GitLab compatibility profile is retained for migration audits and internal checks only.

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
  `docs-mcp-server` (stdio command via `@arabold/docs-mcp-server@2.0.4`) for local grounded docs,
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
  `local-skills` (`local-skills-mcp@0.4.4`),
  `skills-search` (`skills-search-mcp@0.2.0`).
- `local-skills` uses `SKILLS_DIR`; default render target is `<repo>/skills`.
  Set `SKILLS_DIR` in `.config/env/tools/.env.tools.local` to override.
- `memory` (`mcp-ai-memory`) requires:
  `DATABASE_URL` and `REDIS_URL`.
- `memory-local` uses `MEMORY_DB_PATH`.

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
  `YOUTRACK_MCP_URL` (use the value from `.config/env/tools/.env.tools.local`) and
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
- `duckdb` resolves `DI_EFFECT_IT_DUCKDB_PATH` from env SSOT and uses `MOTHERDUCK_TOKEN` only when
  the MotherDuck backend is enabled.

Use the built-in data-platform profile:

`python -m di_effect_tooling.mcp install --profile data-platform`

`agentic-verify` is an alias of `data-platform`:

`python -m di_effect_tooling.mcp install --profile agentic-verify`

Or use the example overlay file directly:

`python -m di_effect_tooling.mcp install --shared-config`
`tools/mcp/mcp.data-platform.shared.example.json --skip-shared`

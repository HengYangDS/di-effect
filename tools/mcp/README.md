# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and DECP-2 coordination.

## Layout

- Template config (placeholders for repo root + Python).
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`.
- Shared overlay config for common tools.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`.
- GitLab-first shared overlay profile.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`.
- Docs+memory shared overlay profile.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs-memory.shared.json`.
- Default MCP runtime requirements.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml`.
- Repo overrides (server names + repo package list).
  Path: `.config/tooling/mcp/runtime.toml`.
- MCP runtime + servers live under `di_effect_tooling.mcp` (package code).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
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
- Inspector + contract check (CI-friendly):
  `python -m scripts.run.run_mcp_inspector --strict --smoke --profile docs-memory`.
- Install + validate in one flow:
  `python -m di_effect_tooling.mcp install`, then
  `python -m di_effect_tooling.mcp smoke --use-ai-config` (repeat with `--use-junie-config`).
- Shared overlay lives at
  `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json` and is merged
  unless `--skip-shared` is set.
- Shared tool versions are pinned in the packaged overlay for reproducible installs.
- Targeted or first-run validation:
  `--servers di-effect-ssot,di-effect-runbook` or `--ensure-venv`.
- Validate installed configs:
  `--use-ai-config` or `--use-junie-config`.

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

## Docs + Memory Overlay (Optional)

For quality and token efficiency workflows, use a docs+memory overlay.

- Example overlay file:
  `tools/mcp/mcp.docs-memory.shared.example.json`
- Includes:
  `context7` for version-aware library docs,
  `docs-mcp-server` (SSE endpoint) for local grounded docs,
  `mcp-ai-memory` for semantic memory retrieval across sessions,
  `memory-lite` fallback based on `@modelcontextprotocol/server-memory`.

Use the built-in docs+memory profile (recommended):

`python -m di_effect_tooling.mcp install --profile docs-memory`

Or use the example overlay file directly:

`python -m di_effect_tooling.mcp install --shared-config`
`tools/mcp/mcp.docs-memory.shared.example.json --skip-shared`

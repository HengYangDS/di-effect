# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and ACP-2 coordination.

## Layout

- Template config (placeholders for repo root + Python).
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`.
- Shared overlay config for common tools.
  Path: `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`.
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
- Install + validate in one flow:
  `python -m di_effect_tooling.mcp install`, then
  `python -m di_effect_tooling.mcp smoke --use-ai-config` (repeat with `--use-junie-config`).
- Shared overlay lives at
  `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json` and is merged
  unless `--skip-shared` is set.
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

Install with the GitLab-first overlay (and skip the default shared overlay):

`python -m di_effect_tooling.mcp install --shared-config tools/mcp/mcp.gitlab.shared.example.json --skip-shared`

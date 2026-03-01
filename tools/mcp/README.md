# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and ACP-2 coordination.

## Layout

- `tools/mcp/runtime/`: Shared MCP runtime helpers (paths/config/venv/smoke).
- `tools/mcp/servers/`: MCP server entry points (Python, STDIO).
- `tools/mcp/templates/mcp.json`: Template config (placeholders for repo root + Python).
- `tools/mcp/templates/mcp.shared.json`: Shared overlay config for common tools.
- `tools/mcp/cli.py`: Unified MCP CLI (install/smoke/render/paths).
- `tools/mcp/install.py`, `tools/mcp/smoke.py`: Compatibility wrappers (legacy).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- Use `python -m tools.mcp.cli install` to create a local venv and register servers (Junie + `~/.ai`).
- Use `python -m tools.mcp.cli smoke` to validate MCP servers; logs are written under `var/tools/mcp/smoke/`.
- Use `python -m tools.mcp.cli render --output <path>` to render a merged config.
- Use `python -m tools.mcp.cli paths` or `python -m tools.mcp.cli list` for quick diagnostics.
- Use `python -m scripts.run.run_mcp_setup` to install + smoke-test both clients in one run.
- `python -m tools.mcp.install` and `python -m tools.mcp.smoke` remain as legacy wrappers.
- Shared overlay lives at `tools/mcp/templates/mcp.shared.json` and is merged unless `--skip-shared` is set.
- Add `--servers di-effect-ssot,di-effect-runbook` or `--ensure-venv` for targeted or first-run validation.
- Add `--use-ai-config` or `--use-junie-config` to validate installed MCP configs.

# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and ACP-2 coordination.

## Layout

- `tools/mcp/servers/`: MCP server entry points (Python, STDIO).
- `tools/mcp/mcp.json`: Template config (placeholders for repo root + Python).
- `tools/mcp/install.py`: One-click install for PyCharm AI Assistant + Junie (cross-platform).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- Use `python -m tools.mcp.install` to create a local venv and register servers (Junie + `~/.ai`).
- Use `python -m tools.mcp.smoke` to validate MCP servers; logs are written under `var/tools/mcp/smoke/`.
- Add `--servers di-effect-ssot,di-effect-runbook` or `--ensure-venv` for targeted or first-run validation.
- Add `--use-ai-config` or `--use-junie-config` to validate installed MCP configs.

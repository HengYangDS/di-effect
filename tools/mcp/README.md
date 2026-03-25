# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and agent coordination.

---

## OpenSpec Boundary

- Official OpenSpec semantics are CLI-first.
- The official OpenSpec site currently states `No MCP`, so any MCP surface in this
  repository is repo-local rather than an official OpenSpec transport.
- This repository's `openspec` MCP server is a thin local stdio bridge over the CLI.
- Docker packaging provides reproducible runtime for CLI or probe execution; it does not,
  by itself, imply a remote MCP transport.

When documenting or operating OpenSpec here, distinguish these three surfaces explicitly:

1. CLI semantics (`openspec ...`) are the authority.
1. Local stdio MCP bridge delegates to the CLI.
1. Docker packages the runtime used to execute CLI or probe flows.

Repository proof keeps two MCP evidence layers separate:

- actual MCP invocation via `python -m di_effect_tooling.mcp smoke --servers openspec`
- diagnostic readiness snapshot via `spec_bridge_status`

---

## Layout

- Template config (placeholders for repo root + Python).
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json).
- Shared overlay config for common tools.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json).
- Docs segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json).
- Memory-base segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json).
- Memory segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json).
- Skills segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json).
- YouTrack segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json).
- GitLab-first shared overlay profile.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json).
- Data-platform shared overlay profile.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json).
- Generated MCP JSON examples (derived from pkgdata SSOT via sync script).
  Path: `tools/mcp/mcp*.example.json`.
- Default MCP runtime requirements.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml).
- Repo overrides (server names + repo package list).
  Path: [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml).
- MCP assembly SSOT (capabilities/providers/components/profiles/gates).
  Path: [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml).
- MCP runtime + servers live under `di_effect_tooling.mcp` (package code).
- Native spec toolchain MCP server:
  `openspec` (`openspec`, `spec_bridge_status`, `spec_toolchain_probe`).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- `memory-local` defaults `MEMORY_DB_PATH` to `var/tools/mcp/memory/memory.db` when no environment override is provided.
- `local-skills` uses `SKILLS_DIR`; default render target is `<repo>/skills`.
- Repo-local AI config lives at `.ai/mcp/mcp.json` and is maintained via
  `python -m scripts.sync.sync_local_mcp_config` or `just mcp-local-sync`.
- Repo-local `.ai` rendering applies local-safety overrides after SSOT profile composition:
  `memory` is downgraded to the official stdio-safe `@modelcontextprotocol/server-memory`
  when semantic `mcp-ai-memory` would be rendered, and `desktop-commander` is omitted from the
  repo-local output because it currently does not complete MCP initialization reliably in this
  environment.
- `python -m di_effect_tooling.mcp install` applies the same local-safety overrides when writing
  AI Assistant or Junie MCP config files.
- Install the home AI Assistant MCP config with `just mcp-ai-install`.
- Smoke the home AI Assistant MCP config with `just mcp-ai-smoke`.
- Refresh and validate the home AI Assistant MCP config end-to-end with `just mcp-ai-refresh`.
- Install the home Junie MCP config with `just mcp-junie-install`.
- Smoke the home Junie MCP config with `just mcp-junie-smoke`.
- Refresh and validate the home Junie MCP config end-to-end with `just mcp-junie-refresh`.
- Validate the repo-local AI config with `just mcp-local-check`.
- Smoke the repo-local AI config with `just mcp-local-smoke`.
- Refresh and validate the repo-local AI config end-to-end with `just mcp-local-refresh`.
- Run MCP doctor with `just mcp-doctor`.
- Run MCP doctor in strict mode with `just mcp-doctor-strict`.
- Emit MCP doctor diagnostics as JSON with `just mcp-doctor-json`.
- Direct MCP env knobs belong in the tracked tools env SSOT [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example) and the local `.env.tools.local` override, not in hand-edited example JSON.
- Create a local venv and register servers:
  `python -m di_effect_tooling.mcp install`.
- Validate MCP servers; logs are written under `var/tools/mcp/smoke/`:
  `python -m di_effect_tooling.mcp smoke`.
- The repository OpenSpec smoke probe is configured to execute a real `openspec list --json`
  tool call through MCP rather than only bridge-status metadata.
- Preflight diagnostics (runtime, executables, concrete client config files, repo-local `.ai/mcp/mcp.json`
  when present):
  `python -m di_effect_tooling.mcp doctor --json`.
- Assembly schema and integrity validator:
  `python -m di_effect_tooling.mcp validate-assembly --json`.
- Profile composition explainer:
  `python -m di_effect_tooling.mcp explain-profile --profile agentic-memory --json`.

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

## Truth Model

- Tracked MCP truth lives under [`.config/tooling/mcp/`](../../.config/tooling/mcp/):

  - [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml):
    capability/provider/profile/gate composition.
  - [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml):
    concrete server identity plus component/export ownership.
  - [`.config/tooling/mcp/targets.toml`](../../.config/tooling/mcp/targets.toml):
    target-specific payload adaptation rules.
  - [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml):
    runtime defaults, smoke/doctor policy, and host launcher normalization policy.

- Packaged component JSON under
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/)
  `mcp*.shared.json` is a tracked generated materialization layer derived from
  [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml)
  for concrete command payloads consumed by render/install flows.
- The base template
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json)
  remains a tracked template source rather than generated catalog output.
- [example projections in this directory](./) are generated output for human inspection and
  copy/bootstrap use.
  It is not an authority surface and must not be edited as if it were source.
- Legacy combined examples are intentionally removed; profile-level composition truth belongs to
  [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml) plus
  `explain-profile`, not hand-merged example JSON.

---

## Layout

- Template config (placeholders for repo root + Python).
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json).
- Generated shared overlay config for common tools.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json).
- Generated docs segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json).
- Generated memory-base segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json).
- Generated memory segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json).
- Generated skills segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json).
- Generated YouTrack segment overlay.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json).
- Generated GitLab-first shared overlay profile.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json).
- Generated data-platform shared overlay profile.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json).
- Generated MCP JSON examples (derived from packaged MCP materializations via sync script).
  Path pattern: `tools/mcp/mcp*.example.json` (see [tools/mcp/](./)).
- Default MCP runtime requirements and host launcher policy.
  Path: [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml`](../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml).
- Repo overrides (server names, repo package list, runtime policy deltas).
  Path: [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml).
- MCP assembly SSOT (capabilities/providers/components/profiles/gates).
  Path: [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml).
- MCP component/export catalog SSOT.
  Path: [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml).
- MCP target adaptation SSOT.
  Path: [`.config/tooling/mcp/targets.toml`](../../.config/tooling/mcp/targets.toml).
- MCP runtime + servers live under
  [`packages/di-effect-tooling/src/di_effect_tooling/mcp/`](../../packages/di-effect-tooling/src/di_effect_tooling/mcp/).
- Native spec toolchain MCP server:
  `openspec` (`openspec`, `spec_bridge_status`, `spec_toolchain_probe`).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- `memory-local` defaults `MEMORY_DB_PATH` to `var/tools/mcp/memory/memory.db` when no environment override is provided.
- `local-skills` uses `SKILLS_DIR`; default render target is `<repo>/skills`.
- Repo-local AI config lives at `.ai/mcp/mcp.json` and is maintained via
  [`scripts/sync/sync_local_mcp_config.py`](../../scripts/sync/sync_local_mcp_config.py) or
  `just mcp-local-sync`. Keep this project-level config disabled by default for JetBrains AI Chat
  stability; enable it only for focused MCP validation work.
- Repo-local `.ai` rendering applies tracked target rules after SSOT profile composition:
  `memory` is replaced with the stdio-safe fallback while `desktop-commander` remains present for
  the `local-client` target family.
- Host-local MCP projections normalize launcher commands for the current platform:
  Windows uses `.cmd` wrappers for npm-style launchers such as `npx`, while POSIX hosts emit
  the bare launcher name. The managed launcher set and wrapper suffix policy come from
  [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml), not from
  Python-only constants.
- `python -m di_effect_tooling.mcp install` applies the same tracked target rules when writing
  AI Assistant or Junie MCP config files.
- Refresh generated packaged MCP component overlays with:
  [`scripts/sync/sync_mcp_pkgdata.py`](../../scripts/sync/sync_mcp_pkgdata.py).
- Refresh generated example projections with:
  [`scripts/sync/sync_mcp_examples.py`](../../scripts/sync/sync_mcp_examples.py).
- Install the home AI Assistant MCP config with `just mcp-ai-install`.
- Smoke the home AI Assistant MCP config with `just mcp-ai-smoke`.
- Refresh and validate the home AI Assistant MCP config end-to-end with `just mcp-ai-refresh`.
- Install the home Junie MCP config with `just mcp-junie-install`.
- Smoke the home Junie MCP config with `just mcp-junie-smoke`.
- Refresh and validate the home Junie MCP config end-to-end with `just mcp-junie-refresh`.
- Refresh home AI/Junie MCP configs, PyCharm enabled MCP commands, repo-local `.ai/mcp/mcp.json`,
  local `.idea` AI settings, and then re-audit with `just ai-ide-refresh profile=agentic-memory`.
- Validate the repo-local AI config with `just mcp-local-check`.
- Smoke the repo-local AI config with `just mcp-local-smoke`.
- Refresh and validate the repo-local AI config end-to-end with `just mcp-local-refresh`.
- Run MCP doctor with `just mcp-doctor`.
- Run MCP doctor in strict mode with `just mcp-doctor-strict`.
- Emit MCP doctor diagnostics as JSON with `just mcp-doctor-json`.
- MCP smoke is stdio-only. URL-backed remote MCP entries are reported as skipped rather than
  executed because the smoke runtime does not open network transports.
- Direct MCP env knobs belong in the tracked tools env SSOT [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example) and the local override workflow documented in [`.config/env/tools/README.md`](../../.config/env/tools/README.md), not in hand-edited example JSON.
- Create a local venv and register servers:
  `python -m di_effect_tooling.mcp install`.
- Validate MCP servers; logs are written under `var/tools/mcp/smoke/`:
  `python -m di_effect_tooling.mcp smoke`.
- The repository OpenSpec smoke probe is configured to execute a real `openspec list --json`
  tool call through MCP rather than only bridge-status metadata.
- Preflight diagnostics (runtime, executables, concrete client config files, repo-local `.ai/mcp/mcp.json`
  when present):
  `just _mcp args="doctor --profile agentic-memory --json"`.
- Work-tracking runtime truth for the policy-default `control_plane` provider:
  `python -m scripts.run.run_work_tracking_provider --provider control_plane --require-runtime --json-output`.
- Assembly schema and integrity validator:
  `python -m di_effect_tooling.mcp validate-assembly --json`.
- Profile composition explainer:
  `python -m di_effect_tooling.mcp explain-profile --profile agentic-memory --json`.

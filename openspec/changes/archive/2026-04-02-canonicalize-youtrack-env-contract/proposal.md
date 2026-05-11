# Proposal: Canonicalize YouTrack Env Contract

---

## Why

The local YouTrack workflow still had multiple partially overlapping environment surfaces:
`DI_EFFECT_YOUTRACK_URL`, `DI_EFFECT_YOUTRACK_PORT`, `YOUTRACK_MCP_URL`, and
`YOUTRACK_MCP_AUTH_HEADER`. Those values could drift apart across provider readiness, runtime
probes, MCP template rendering, generated shared overlays, and local sync scripts.

That drift created two concrete failures:

- local readiness and probe flows could see stale `localhost:8081` values even when the tracked
  local contract had already moved to one canonical local port;
- MCP template and generated overlay flows could serialize conflicting YouTrack transport shapes by
  mixing repo-local env values, process env overrides, and duplicated `env` blocks.

The repository needs one shared typed YouTrack env contract so local runtime readiness and MCP
projection surfaces converge on the same canonical values.

---

## What Changes

In scope:

- Add one shared typed YouTrack env config helper that canonicalizes local base URL, MCP URL, auth
  header, and runtime endpoint details.
- Make work-tracking runtime env loading, provider status, and runtime probes consume that shared
  canonicalization surface.
- Make MCP template rendering prefer tracked repo-local YouTrack values for YouTrack-specific keys
  and emit canonical local values.
- Refresh generated YouTrack shared MCP overlays and local sync expectations so the transport shape
  uses explicit args and no duplicated `env` block.
- Add targeted unit coverage for the canonicalized YouTrack env and MCP rendering behavior.

Out of scope:

- YouTrack admin recovery behavior.
- Broad MCP smoke workflow changes outside the YouTrack env contract.
- Work-tracking provider policy or single-master authority changes.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=local YouTrack readiness helpers MUST canonicalize repo-local base
  URL, MCP URL, auth header, and runtime endpoint details from one shared env contract before
  provider status or runtime probes evaluate readiness; facet:lifecycle=runtime; facet:surface=cli;
  facet:execution=host; facet:authority=repo-local
- `mcp-configuration-governance`: change=YouTrack MCP template rendering and generated shared
  overlays MUST use the canonical repo-local YouTrack runtime values without duplicating conflicting
  env-only transport configuration; facet:target=local-client,shared-overlay;
  facet:surface=template,catalog,projection

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/env/tools/.env.tools.example`
  - `.config/tooling/mcp/catalog.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/config`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/_config_template_env.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/templating/template_contract.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/env_contract.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/provider.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/runtime_env.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/runtime_probe.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/services/tools_env.py
    ```

  - targeted package-owned regression tests under `tests/unit/di_effect_tooling/`
  - `tools/mcp/mcp.youtrack.shared.example.json`

- Interfaces, migrations, or operational risks:

  - Local YouTrack defaults now converge on port `8080`.
  - Repo-local YouTrack env values win for YouTrack-specific MCP template keys when tracked local
    env files are present.
  - Generated YouTrack shared overlays now pass URL and auth through explicit `mcp-remote` args
    instead of duplicating the same values under an `env` block.

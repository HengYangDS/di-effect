# Proposal: Converge YouTrack Env Contract

---

## Why

Local YouTrack runtime, MCP projection, and proof scripts were still deriving URL, auth, and port
values through multiple helper paths. That left the repo with two classes of drift:

- local `8080` and `8081` defaults could diverge between runtime probes, env overlays, and MCP
  examples
- scripts and config templates could rebuild YouTrack MCP values with string concatenation instead
  of one shared contract

The repo needs one authoritative YouTrack env resolver so runtime readiness, local MCP projections,
and proof surfaces all observe the same canonical values.

---

## What Changes

In scope:

- Add `resolve_youtrack_env_config()` as the single public YouTrack env normalization surface.
- Route provider status, runtime env overlay loading, runtime probes, bootstrap flows, local env
  sync, MCP template env rendering, and YouTrack POC probes through the typed resolver.
- Converge the tracked local YouTrack default to `DI_EFFECT_YOUTRACK_PORT=8080` and remove redundant
  YouTrack MCP env passthrough from shared MCP config payloads.
- Update docs, examples, and tests so the canonical local YouTrack env contract is explicit.

Out of scope:

- Changing the single-master work-tracking provider policy.
- Adding automatic local runtime resets or data migration behavior.
- Changing remote, managed YouTrack endpoint conventions outside the tracked local contract.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=local YouTrack runtime readiness helpers, env overlays, and proof
  scripts MUST resolve base URL, MCP URL, auth header, and runtime endpoint details through one
  shared typed env contract; facet:lifecycle=runtime; facet:surface=cli,script;
  facet:consumer=agent,hybrid; facet:authority=repo-local
- `mcp-configuration-governance`: change=tracked local MCP template and shared YouTrack payloads
  MUST derive their YouTrack endpoint and auth values from the shared env contract and MUST NOT keep
  redundant server-local YouTrack env passthrough fields; facet:surface=config;
  facet:consumer=local-client; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/env/tools/.env.tools.example`
  - `.config/tooling/mcp/catalog.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/env_contract.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/runtime_env.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/runtime_probe.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/provider.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/_config_template_env.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/services/tools_env.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/ops/bootstrap_agentic_team_workspace.py
    ```

  - `package-owned YouTrack runtime convergence surface`
  - `tests/unit/di_effect_tooling/*`
  - `tests/unit/di_effect_tooling/`
  - `tools/mcp/mcp.youtrack.shared.example.json`
  - `tools/youtrack/README.md`

- Interfaces, migrations, or operational risks:

  - local YouTrack defaults now converge on `8080` as the tracked port contract
  - historical `8081` inputs remain supported as normalization inputs for local loopback drift
  - callers should migrate to `resolve_youtrack_env_config()` instead of importing older public
    YouTrack helper functions

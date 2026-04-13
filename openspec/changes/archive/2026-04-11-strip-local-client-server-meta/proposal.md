# Proposal: Strip Local-Client Server Meta

______________________________________________________________________

## Why

The tracked `local-client` MCP adaptation already replaces semantic `memory`
with a stdio-safe fallback and preserves `desktop-commander`, but concrete
server payloads can still carry server-level `_meta` fields that local AI
clients do not consume consistently. That leaves the rendered local-client
contract partially explainable from target rules and partially dependent on
consumer tolerance for server metadata.

This change makes the compatibility boundary explicit: once a payload is
adapted for an AI, Junie, or equivalent local client, server-level `_meta`
fields are removed from the exported server payloads. That keeps the rendered
contract aligned with the repo-local sanitize path and closes the gap in MCP
render validation.

______________________________________________________________________

## What Changes

In scope:

- Strip concrete server `_meta` keys during `local-client` target adaptation.
- Tighten the MCP render contract so adapted local-client payloads fail if any
  server-level `_meta` survives.
- Align sanitize and render tests with the explicit local-client contract.

Out of scope:

- Changing non-`local-client` target families.
- Changing tracked MCP catalog ownership, profile composition, or server
  selection.
- Changing env sanitization beyond the existing local-client behavior.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mcp-configuration-governance`: change=local-client target adaptation and
  repo-local projections strip concrete server `_meta` keys after declarative
  replacement so rendered payloads stay compatible with local AI clients;
  facet:target=local-client; facet:surface=render,projection

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/targets.py`
  - `scripts/checks/check_mcp_render_contract.py`
  - `tests/unit/di_effect_tooling/test_mcp_config.py`
  - `tests/unit/di_effect_tooling/test_mcp_targets.py`
  - `tests/unit/scripts/test_check_mcp_render_contract.py`
  - `tests/unit/scripts/test_sync_local_mcp_config.py`

- Interfaces, migrations, or operational risks:

  - Local-client MCP payloads will no longer expose server-level `_meta`.
  - Non-local-client MCP payloads keep the existing tracked server metadata.
  - Validation remains local-contract focused: render checks plus targeted MCP
    sanitize tests.

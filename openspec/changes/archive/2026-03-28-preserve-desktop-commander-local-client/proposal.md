# Proposal: Preserve Desktop Commander for Local-Client MCP Targets

______________________________________________________________________

## Why

The tracked MCP catalog already exports `desktop-commander` as part of the shared core
profile, but the `local-client` target family currently strips it back out during AI,
Junie, and repo-local projection. That target-specific removal makes the rendered
local-client config diverge from the shared profile for no longer accepted reason and
breaks workflows that now require `desktop-commander` to be present in MCP configs.

The repository needs one consistent rule: local-client projections may replace semantic
memory with the stdio-safe fallback, but they must keep `desktop-commander`.

______________________________________________________________________

## What Changes

In scope:

- Remove the tracked `local-client` target rule that drops `desktop-commander`.
- Keep the existing semantic-memory replacement rule for local-client targets.
- Update MCP contract checks, install/sync behavior expectations, and repo-local MCP docs
  so `desktop-commander` is preserved end to end.
- Prevent MCP smoke from misclassifying `desktop-commander` as failed when the server
  completed handshake successfully and only emitted a shutdown-time broken-resource error.
- Refresh the tracked repo-local `.ai/mcp/mcp.json` projection so it contains
  `desktop-commander`.

Out of scope:

- Changing the `desktop-commander` package, version, or shared-core ownership.
- Changing non-local-client target families.
- Reworking the semantic-memory fallback behavior.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mcp-configuration-governance`: change=preserve `desktop-commander` in local-client MCP
  projections; facet:target=local-client,server=desktop-commander

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/mcp/targets.toml](../../../../.config/tooling/mcp/targets.toml)
  - [scripts/checks/check_mcp_render_contract.py](../../../../scripts/checks/check_mcp_render_contract.py)
  - [scripts/sync/sync_local_mcp_config.py](../../../../scripts/sync/sync_local_mcp_config.py)
  - [tests/unit/di_effect_tooling/test_mcp_cli.py](../../../../tests/unit/di_effect_tooling/test_mcp_cli.py)
  - [tests/unit/di_effect_tooling/test_mcp_config.py](../../../../tests/unit/di_effect_tooling/test_mcp_config.py)
  - [tests/unit/di_effect_tooling/test_mcp_targets.py](../../../../tests/unit/di_effect_tooling/test_mcp_targets.py)
  - [tests/unit/scripts/test_check_mcp_render_contract.py](../../../../tests/unit/scripts/test_check_mcp_render_contract.py)
  - [tests/unit/scripts/test_sync_local_mcp_config.py](../../../../tests/unit/scripts/test_sync_local_mcp_config.py)
  - `.ai/mcp/mcp.json`
  - [tools/mcp/README.md](../../../../tools/mcp/README.md)

- Interfaces, migrations, or operational risks:

  - AI, Junie, and repo-local MCP configs will now retain `desktop-commander` after target
    adaptation.
  - Contract and doctor checks must reject future regressions that remove
    `desktop-commander` from local-client projections.

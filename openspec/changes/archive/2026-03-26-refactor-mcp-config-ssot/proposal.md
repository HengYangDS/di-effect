# Proposal: Refactor MCP Configuration SSOT

______________________________________________________________________

## Why

The repository's MCP configuration model currently splits truth across multiple layers
that do not own distinct invariants. Profile composition lives in
`.config/tooling/mcp/assembly.toml`, concrete server payloads live in packaged JSON
resources, and target-specific compatibility behavior lives in Python sanitization
helpers. The result is not a real SSOT: one behavior change often requires edits in
config, package data, and runtime code at the same time.

The current model is also not MECE. The same exported server name can be legalized in
multiple component overlays through implicit override order, and local client adaptation
is encoded as branch logic instead of tracked rules. That makes dynamic change brittle,
increases review cost, and hides configuration semantics in places that should be
materialized outputs rather than owners.

______________________________________________________________________

## What Changes

In scope:

- Introduce a new live capability, `mcp-configuration-governance`, to own the MCP
  configuration composition and export model.
- Define the target MCP end-state as responsibility-specific tracked surfaces:
  `assembly.toml` for capability and profile composition, `targets.toml` for target
  adaptation, `runtime.toml` for runtime policy, and a future `catalog.toml` for
  concrete server ownership.
- Implement phase 1 by moving AI/Junie/repo-local target adaptation rules out of Python
  and into tracked MCP target config.
- Keep compatibility wrappers thin while the concrete server catalog migration remains a
  follow-up phase.
- Add focused tests that prove target adaptation is now driven by tracked config.

Out of scope:

- Rewriting all packaged MCP JSON overlays into generated artifacts in the same patch.
- Changing MCP server implementation behavior or adding new MCP clients.
- Changing official OpenSpec lifecycle semantics or introducing vendor-specific MCP truth
  at `.ai/`, `.junie/`, or other host-local roots.

______________________________________________________________________

## Capabilities

### New Capabilities

- `mcp-configuration-governance`: primary invariant=one declarative MCP configuration model maps capability selection, concrete server ownership, and target-specific exports without overlapping truth; reason=no existing live capability owns the MCP composition model itself, and the current behavior is split across assembly config, packaged JSON overlays, and Python sanitization logic

### Modified Capabilities

None.

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/mcp/targets.toml](../../../../.config/tooling/mcp/targets.toml)
  - [.config/tooling/mcp/assembly.toml](../../../../.config/tooling/mcp/assembly.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/targets.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/targets.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
  - [scripts/sync/sync_local_mcp_config.py](../../../../scripts/sync/sync_local_mcp_config.py)
  - [tests/unit/di_effect_tooling/test_mcp_config.py](../../../../tests/unit/di_effect_tooling/test_mcp_config.py)
  - [tests/unit/di_effect_tooling/test_mcp_cli.py](../../../../tests/unit/di_effect_tooling/test_mcp_cli.py)
  - [tests/unit/di_effect_tooling/test_mcp_targets.py](../../../../tests/unit/di_effect_tooling/test_mcp_targets.py)

- Interfaces, migrations, or operational risks:

  - Phase 1 removes hardcoded target adaptation from Python, but concrete server truth
    still remains materialized in packaged JSON until the planned catalog migration.
  - Future work will need to introduce `catalog.toml` and replace implicit component
    override order with explicit concrete-server ownership and export selection.
  - Local client refresh flows continue to work through compatibility wrappers during the
    migration, so downstream users do not need a flag day.

# Delta for Mcp Bridge Contracts

______________________________________________________________________

## ADDED Requirements

### Requirement: OpenSpec MCP Bridge Proof Reuses Native Smoke

Repository proof lanes MUST validate the `openspec` MCP bridge through the tracked `di_effect_tooling.mcp smoke` surface or an equivalent protocol-level smoke path instead of synthetic helper-only probes.

#### Scenario: Full-chain drill uses a real MCP tool invocation

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN MCP bridge proof executes
- THEN the drill MUST call the tracked MCP smoke surface for the `openspec` server
- AND the smoke path MUST execute an actual `openspec` MCP tool call rather than only bridge-status metadata

#### Scenario: MCP smoke failure blocks bridge readiness

- GIVEN the `openspec` MCP server cannot satisfy the smoke contract
- WHEN the full-chain drill evaluates bridge readiness
- THEN the drill verdict MUST fail or block
- AND the retained evidence MUST show the MCP smoke failure explicitly

______________________________________________________________________

## REMOVED Requirements

### Requirement: OpenSpec Workflow Skills Stay Agent-Agnostic

- Reason: shared workflow skills are an agent-surface ownership concern rather than an MCP bridge concern.
- Migration: use `agent-surface-contracts` for shared OpenSpec workflow skill requirements.

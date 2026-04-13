# Proposal: Structured CLI report payloads

## Why

The repository already has a stable human-facing report style for check scripts, MCP tooling, and
resource commands. The gap is that those same report surfaces do not expose one stable structured
payload when JSON logging is enabled or when higher-level tooling wants to capture report metadata
without scraping formatted text.

That leaves two weak outcomes:

- human-readable output is clear, but machine consumers must infer sections from rendered text; and
- individual CLIs rebuild report metadata ad hoc instead of reusing one shared presentation
  contract.

This change closes that gap by making the shared CLI reporting helpers emit canonical text and
stable structured report metadata from the same source sections.

______________________________________________________________________

## What Changes

- add one shared section-payload contract in `di_effect_tooling.cli.presentation`
- allow `emit_report(...)` to carry structured metadata in JSON mode while preserving plain-text
  stream output
- update governed check-reporting helpers, MCP CLI report surfaces, and resource resolution output
  to build text from structured section payloads instead of duplicating rendering logic
- add regression coverage for output metadata, check failure and usage/help reports, MCP report
  sections, and resources output

Out of scope:

- changing the human-facing report layout
- introducing backend-specific wrappers or report shims
- adding remote transport or persistence semantics to CLI reports

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=governed CLI proof and MCP report surfaces MUST preserve their
  canonical human-readable rendering while emitting stable structured report metadata from the same
  section payload contract when routed through the shared output adapter;
  facet:lifecycle=runtime,validation; facet:surface=cli,mcp; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/cli/output.py`
- `packages/di-effect-tooling/src/di_effect_tooling/cli/presentation.py`
- `packages/di-effect-tooling/src/di_effect_tooling/cli/check_reporting.py`
- `packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py`
- `packages/di-effect-cli/src/di_effect_cli/resources/commands.py`
- `tests/unit/di_effect_tooling/test_output.py`
- `tests/unit/di_effect_tooling/test_mcp_cli.py`
- `tests/unit/di_effect_cli/test_resources_commands.py`
- `tests/unit/scripts/test_check_module_dependency_contracts.py`
- `tests/unit/scripts/test_check_usage_outputs.py`

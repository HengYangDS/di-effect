# Proposal: Align MCP module dependency boundaries

## Why

`python -m scripts.checks.check_module_dependency_contracts` currently reports MCP boundary drift in
two places:

- MCP CLI presentation code reaches into MCP runtime helpers from the broad `di-effect-tooling.cli`
  scope; and
- MCP entrypoints rely on repo/work-tracking helpers through direct same-assembly imports that no
  longer match the tracked module dependency contract.

There is also one undefined target scope for
`di_effect_tooling.repo.runbook_registry_inventory`, which means the runbook MCP server is reading
an owned repo helper that the contract registry does not classify at all.

This change restores contract alignment without widening the generic CLI surface.

______________________________________________________________________

## What Changes

- route MCP repo-root, PYTHONPATH, and work-provider runtime probe access through MCP runtime
  adapters
- keep MCP path report sections formatting-only by passing resolved config paths from the MCP CLI
- classify `repo.runbook_registry_inventory` under a declared repo policy module scope
- update the tracked module dependency contract to reflect the MCP runtime to work-tracking adapter
  boundary

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: change=assembly-internal dependency contracts for MCP surfaces MUST
  keep typed module ownership aligned with runtime adapters and declared repo-policy helpers so
  same-assembly boundary checks do not rely on undeclared imports or undefined target scopes;
  facet:lifecycle=validation,runtime; facet:surface=cli,repo-local; facet:authority=repo-local

______________________________________________________________________

## Impact

- [module_dependency_contracts.toml](../../../../.config/tooling/repo/module_dependency_contracts.toml)
- [mcp_report_sections.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/cli/mcp_report_sections.py)
- [__main__.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py)
- [cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
- [bootstrap.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/bootstrap.py)
- [work_provider_probe.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/work_provider_probe.py)
- [test_module_dependency_contracts_policy.py](../../../../tests/unit/di_effect_tooling/test_module_dependency_contracts_policy.py)

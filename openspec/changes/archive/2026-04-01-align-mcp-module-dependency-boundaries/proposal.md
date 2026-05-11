# Proposal: Align MCP module dependency boundaries

## Why

`di-effect repo check dependencies module-contracts` reports MCP boundary drift in two places:

- MCP CLI presentation code reaches into MCP runtime helpers from the broad `di-effect-tooling.cli`
  scope; and
- MCP entrypoints rely on repo/work-tracking helpers through direct same-assembly imports that no
  longer match the tracked module dependency contract.

There is also one undefined target scope for `di_effect_tooling.repo.runbook_registry_inventory`,
which means the runbook MCP server is reading an owned repo helper that the contract registry does
not classify at all.

This change restores contract alignment without widening the generic CLI surface.

---

## What Changes

- route MCP repo-root, PYTHONPATH, and work-provider runtime probe access through MCP runtime
  adapters
- keep MCP path report sections formatting-only by passing resolved config paths from the MCP CLI
- classify `repo.runbook_registry_inventory` under a declared repo policy module scope
- update the tracked module dependency contract to reflect the MCP runtime to work-tracking adapter
  boundary

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: change=assembly-internal dependency contracts for MCP surfaces MUST
  keep typed module ownership aligned with runtime adapters and declared repo-policy helpers so
  same-assembly boundary checks do not rely on undeclared imports or undefined target scopes;
  facet:lifecycle=validation,runtime; facet:surface=cli,repo-local; facet:authority=repo-local

---

## Impact

- [module_dependency_contracts.toml][ref-1]
- [mcp_report_sections.py][ref-2]
- [**main**.py][ref-3]
- [cli.py][ref-4]
- [bootstrap.py][ref-5]
- [work_provider_probe.py][ref-6]
- [test_module_dependency_contracts_policy.py][ref-7]

[ref-1]: ../../../../.config/tooling/repo/module_dependency_contracts.toml
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/cli/reporting/mcp/sections.py
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli/__init__.py
[ref-5]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations
[ref-6]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/host/work_provider_probe.py
[ref-7]: ../../../../tests/unit/di_effect_tooling/repo/policy/contracts/test_module_dependency_contracts.py

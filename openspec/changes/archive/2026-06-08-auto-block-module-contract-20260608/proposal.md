# Proposal: Auto-Block Module Contract

---

## Why

`di_effect_tooling.docs.automation.auto_blocks.render` now reuses the examples catalog projection
renderer from `di_effect_tooling.workflow.execution.example_docs`. The target helper existed beside
`example_catalog.py`, but `.config/tooling/repo/module_dependency_contracts.toml` did not classify
it under a typed module scope, so strict publication proof reported an undefined same-assembly
target.

## What Changes

In scope:

- Classify `workflow/execution/example_docs.py` under the existing
  `mod:di-effect-tooling.workflow.execution` scope.
- Add a default contract test assertion for that owned path.
- Add OpenSpec coverage for workflow execution helper modules used by docs automation.

Out of scope:

- Moving the examples catalog projection renderer.
- Adding a second renderer in docs automation.
- Weakening module dependency validation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=workflow-execution-module-scope; reuse=extend; change=Workflow
  execution helper modules imported by docs automation must be owned by the existing typed module
  scope so same-assembly dependency validation resolves concrete targets;
  facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local

## Impact

- `.config/tooling/repo/module_dependency_contracts.toml`
- `tests/unit/di_effect_tooling/repo/module/test_contracts.py`
- `openspec/specs/repo-ontology-governance/spec.md`

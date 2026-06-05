# Proposal: Module Dependency Scope Contract Fix

---

## Why

The pre-push full policy gate failed because two same-assembly target modules in `di-effect-tooling`
were not covered by any `module_dependency_contracts.toml` scope:

- `di_effect_tooling.repo.openspec_spec.control_plane_audit.report`
- `di_effect_tooling.workflow.execution.example_catalog`

The imports themselves are within existing ownership boundaries. The contract metadata missed the
new helper surfaces, so strict module dependency proof reported undefined target scopes.

## What Changes

In scope:

- Add `repo.openspec_spec/control_plane_audit/` to the existing
  `mod:di-effect-tooling.repo.openspec_spec` scope.
- Add `workflow/execution/example_catalog.py` to the existing
  `mod:di-effect-tooling.workflow.execution` scope.
- Allow the existing OpenSpec spec support scope to depend on the canonical repo artifact defaults
  registry used by the audit report helper.
- Validate module dependency contracts directly and through changed-scope policy.

Out of scope:

- Adding a new module dependency scope.
- Adding broad dependency permissions beyond the concrete artifact-defaults registry edge.
- Moving imports or changing runtime behavior.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=module-dependency-scope-coverage; reuse=extend; change=Module
  dependency scope metadata covers the new OpenSpec audit helper and workflow example catalog helper
  and declares the audit helper's artifact-defaults dependency; facet:lifecycle=validation;
  facet:surface=schema; facet:authority=repo-local

## Impact

- `.config/tooling/repo/module_dependency_contracts.toml`

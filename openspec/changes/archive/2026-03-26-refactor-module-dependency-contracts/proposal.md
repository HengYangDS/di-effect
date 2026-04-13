# Proposal: Refactor Module Dependency Contracts

______________________________________________________________________

## Why

The repository now has two typed dependency-governance layers: package assembly contracts for
`Assembly -> Assembly` edges and import-boundary contracts for non-package `SourceScope -> Assembly` edges. The missing piece is `Module -> Module` direction inside one assembly, where
coupling still drifts through path folklore and informal directory conventions.

That gap is now the main blocker for safe destructive restructuring. Overloaded assemblies such as
`di-effect-tooling` can only be split, merged, or stabilized cleanly when their internal slices are
first modeled as typed RepoOS modules with explicit allowed edges.

______________________________________________________________________

## What Changes

In scope:

- Add RepoOS-native module dependency contracts for assembly-internal static imports.
- Introduce policy loading, analysis, and check surfaces for typed module-scope governance.
- Land the first governed module scopes for `di-effect-tooling`, focusing on the currently
  overloaded MCP, tools, work-tracking, and shared support slices.
- Wire the new contract surface into repository policy/docs so the contract becomes SSOT-backed.

Out of scope:

- A full package split or rename of `di-effect-tooling`.
- Mandatory module-contract coverage for every package in the repository.
- Runtime DI, plugin, or optional-dependency redesign beyond static dependency governance.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=add typed module dependency contracts for assembly-internal static
  import direction; facet:governance=module
- `package-isolation`: change=refine package isolation with typed module identities beneath the
  assembly boundary; facet:governance=module
- `repo-ontology-governance`: change=bind assembly-internal dependency contracts to RepoOS Module
  IDs plus owning assembly IDs; facet:repoos=module

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/module_dependency_contracts.toml](../../../../.config/tooling/repo/module_dependency_contracts.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/\*](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
  - [scripts/checks/check_module_dependency_contracts.py](../../../../scripts/checks/check_module_dependency_contracts.py)
  - [tests/unit/di_effect_tooling/\*](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/\*](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - `di-effect-tooling` internal slices gain explicit static dependency contracts before any later
    package split.
  - Repo policy execution adds one new contract gate and one new canonical policy file.

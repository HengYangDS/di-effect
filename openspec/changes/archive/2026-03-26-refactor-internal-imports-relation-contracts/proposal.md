# Proposal: Refactor Internal Import Contracts To Typed Boundary Relations

______________________________________________________________________

## Why

The current `internal_imports` stack still carries the deepest leftover package-tier matrix in the
repository. One policy file and one gate mix two independent invariants: package code must declare
the internal assemblies it imports, and non-package surfaces such as `tests/`, `examples/`,
`scripts/`, and `tools/` must obey explicit static import boundaries. The current design encodes
both through a global layer matrix plus path heuristics, which conflicts with ADR-038 and the live
`layer-direction` spec.

The current sync step makes the problem worse. `scripts/sync/sync_internal_imports_policy.py`
re-derives `path_allowed_packages` from the current AST, which turns a would-be canonical contract
into a projection of the implementation. That breaks SSOT, weakens reviewability, and keeps the
repo dependent on folder-era semantics even after package dependency governance moved to explicit
assembly contracts.

______________________________________________________________________

## What Changes

In scope:

- Replace the `internal_imports.toml` layer matrix with RepoOS-aligned typed import boundary
  contracts for non-package surfaces.
- Split package import declaration enforcement from non-package import boundary enforcement.
- Reuse `assembly_dependency_contracts` as the sole package-to-package dependency direction
  contract instead of duplicating package-tier rules in a second policy.
- Remove sync-generated path package allowlists and make boundary allowlists explicitly authored.
- Preserve compatibility entrypoints for legacy `internal_imports` consumers while switching
  canonical names and docs to the new contract model.

Out of scope:

- Rewriting runtime dynamic import loading or plugin discovery behavior.
- Introducing a repo-wide catalog for every `ProofSet`, `Narrative`, `Action`, and
  `EnvironmentShell` instance beyond the import-boundary source scopes needed here.
- Bulk package moves or broader package decomposition waves.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=replace the repository-wide internal-import layer matrix with typed
  import-boundary contracts that validate packages through assembly dependency contracts and
  non-package surfaces through RepoOS-aligned source scopes; facet:surface=schema,docs;
  facet:lifecycle=authoring,validation
- `package-isolation`: change=require package code imports to be both declared in package metadata
  and permitted by assembly dependency contracts without relying on a second package-tier matrix;
  facet:surface=schema,docs; facet:lifecycle=authoring,validation
- `repo-ontology-governance`: change=bind non-package import boundary policy rows to RepoOS asset
  kinds, surface roles, and typed source scope IDs so path prefixes remain storage coordinates
  rather than semantic owners; facet:surface=schema,docs; facet:lifecycle=authoring,validation

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/config_layout.toml](../../../../.config/tooling/repo/config_layout.toml)
  - [.config/tooling/repo/import_boundary_contracts.toml](../../../../.config/tooling/repo/import_boundary_contracts.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/import_boundary_contracts_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/import_boundary_contracts_policy.py)
  - [scripts/checks/check_internal_imports.py](../../../../scripts/checks/check_internal_imports.py)
  - [scripts/checks/check_import_boundary_contracts.py](../../../../scripts/checks/check_import_boundary_contracts.py)
  - [scripts/checks/check_package_import_contracts.py](../../../../scripts/checks/check_package_import_contracts.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [tests/unit/scripts/test_check_internal_imports.py](../../../../tests/unit/scripts/test_check_internal_imports.py)
  - `tests/unit/scripts/test_run_policy.py`

- Interfaces, migrations, or operational risks:

  - Compatibility wrappers must remain until downstream callers stop referencing
    `internal_imports.toml` and `check_internal_imports.py`.
  - `run_policy` labels and generated inventory surfaces will change because one overloaded gate
    becomes two MECE gates.

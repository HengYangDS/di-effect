# Proposal: Govern compat provider dependency authority

______________________________________________________________________

## Why

The repository already carries a canonical compatibility-authority registry, but raw provider
dependency ownership still leaks through a separate `assembly_dependency_contracts` special case.
That split leaves the real invariant under-modeled: if a compatibility capability is already owned
by one canonical authority, governed packages should not re-declare the raw provider dependency or
reconstruct a second implementation path.

The current `core_forbidden_external_dependencies = ["attrs"]` rule proves the gap. It enforces one
example for one package, but it does not express the underlying authority contract, it does not
cover the other raw compat providers already owned by `di-effect-compat`, and it forces future
maintenance to add more point fixes instead of extending the registry that already owns the
capability model.

This change closes that gap by deriving raw compat-provider dependency ownership directly from the
tracked compatibility-authority policy, updating proof and architecture specs to describe the
single-authority rule, and retiring the old core-only forbidden-dependency rule once the derived
proof is in place.

______________________________________________________________________

## What Changes

In scope:

- extend `compat_capability_authority.toml` so each governed authority can declare the raw external
  dependencies it owns
- teach the compatibility-authority policy loader to validate single ownership for those raw
  dependencies and expose one canonical ownership map for proof tooling
- update `check_assembly_dependency_contracts.py` so raw compat-provider dependency violations are
  derived from the authority registry instead of a standalone core-only attrs list
- retire `core_forbidden_external_dependencies` from `assembly_dependency_contracts`
- update the live `layer-direction` and `proof-baseline` specs so the ownership principle is stated
  once at the authority level rather than as a one-off dependency patch

Out of scope:

- full convergence of the separate compat-import policy onto the authority registry
- changing runtime compat module layouts or public import surfaces
- adding semantic duplicate-implementation detection beyond dependency ownership in this branch

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=governed compatibility capabilities MUST keep raw provider dependency
  ownership on the canonical authority package instead of re-declaring provider packages in other
  governed package manifests; facet:lifecycle=design,validation; facet:surface=compat,package-metadata;
  facet:authority=repo-local
- `proof-baseline`: change=repo-local proof gates MUST derive raw compat-provider dependency
  ownership from the tracked compatibility-authority policy and fail non-owner packages that
  re-declare governed provider dependencies; facet:lifecycle=validation; facet:surface=cli,policy,schema;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/compat_capability_authority.toml`
  - `.config/tooling/repo/assembly_dependency_contracts.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/tier_dependencies_policy.py`
  - `scripts/checks/check_assembly_dependency_contracts.py`
  - `tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py`
  - `tests/unit/di_effect_tooling/test_tier_dependencies_policy.py`
  - `tests/unit/scripts/test_check_assembly_dependency_contracts.py`
  - `tests/unit/scripts/test_check_tier_dependencies.py`
  - `openspec/specs/layer-direction/spec.md`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - governed raw compat-provider dependencies now have one canonical owner source of truth
  - future provider additions extend the authority registry instead of adding more package-local
    forbidden-dependency rules
  - the old `core_forbidden_external_dependencies` surface retires, so any remaining consumers must
    move to the authority-derived contract

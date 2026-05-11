# Proposal: close-kernel-convergence-import-residue

---

## Why

Kernel-convergence closeout exposed residual examples and tests that still import `Computation`
from the declaration-only `di_effect_core.computation` package root. The public import contract now
requires concrete-module imports for those symbols, so the residual imports must be aligned before
closure can be trusted.

## What Changes

In scope:

- Update documentation examples and injector tests to import `Computation` from
  `di_effect_core.computation.core`.
- Keep package-root re-export compatibility out of scope.
- Preserve runtime behavior; this is an import-contract cleanup only.

Out of scope:

- Adding new public alias surfaces.
- Changing computation or injector behavior.
- Changing remote publication or branch promotion policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: subject=public-import-contract-closeout; reuse=extend; change=active docs
  and tests must use concrete-module imports for declaration-only package-root symbols during
  kernel-convergence closeout; facet:lifecycle=validation; facet:surface=docs;
  facet:consumer=human,agent; facet:authority=repo-local

## Impact

- Affected docs:

  - `docs/adr/accepted/adr-002-effect-five-layer.md`
  - `docs/adr/accepted/adr-034-pipeline-dsl-specification.md`
  - `docs/architecture/architecture-layers/core-components.md`
  - `docs/architecture/architecture-layers/five-layer-architecture.md`
  - `docs/architecture/architecture-layers/module-dependencies-and-extensions.md`
  - `docs/architecture/framework-overview-quick-start-and-api-reference.md`

- Affected tests:

  - `tests/unit/di_effect_core/test_injector.py`
  - `tests/unit/di_effect_core/test_injector_plan_cache.py`
  - `tests/unit/di_effect_core/test_injector_wrappers.py`

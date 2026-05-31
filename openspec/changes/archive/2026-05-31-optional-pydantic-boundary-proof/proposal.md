# Proposal: Optional Pydantic Boundary Proof

---

## Why

Pydantic is still an optional integration surface, but the current proof boundary is split: the
policy says `di-effect-stdlib[pydantic]` owns the optional Pydantic surface, while generated
optional profile lockfiles can resolve transitive Pydantic versions independently. That leaves two
failure modes:

- a base optional Pydantic lock can drift below the repo-owned Pydantic floor without a policy
  failure;
- a profile lock can be held below that floor by an upstream dependency without a bounded,
  machine-checked exception.

The concrete case is `requirements-optional-pydantic-governance.lock`: the resolver keeps
`pydantic==2.11.10` because stable `openmetadata-ingestion==1.12.9.0` declares
`pydantic>=2.7.0,<2.12`. On 2026-05-31, forcing the repo base floor into that profile was
unsatisfiable, so the correct closure is an explicit, dependency-backed exception plus a checker
that fails when the exception becomes stale or spreads.

## What Changes

In scope:

- Extend `.config/tooling/repo/optional_dependencies.toml` with a Pydantic lock-family policy.
- Enforce that the base optional Pydantic lock stays at or above the repo-owned Pydantic floor.
- Enforce that profile locks remain in the Pydantic 2 runtime family.
- Require any profile lock below the base floor to match a bounded exception tied to a concrete
  upstream dependency and expiry condition.
- Reuse the existing CI runtime policy check so optional dependency posture is proven with the same
  runtime gate family.

Out of scope:

- Promoting Pydantic into a mandatory dependency.
- Enabling prerelease `openmetadata-ingestion` solely to chase the base Pydantic floor.
- Migrating the CLI framework from Typer to Cyclopts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=optional-pydantic-boundary; reuse=extend; change=runtime readiness
  must prove optional Pydantic policy, generated optional lockfiles, and bounded profile exceptions
  from the optional dependency authority.

## Impact

- Affected code/tests:

  - `.config/tooling/repo/optional_dependencies.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/optional_dependencies.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/config/ci_runtime_policy.py
    ```

  - `tests/unit/di_effect_tooling/repo/test_optional_dependencies_policy.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_runtime_policy.py`

- Operational risk:

  - The checker becomes stricter for optional Pydantic lockfiles. A future stable
    `openmetadata-ingestion` release that supports the base floor will fail the stale exception path
    until the lock and policy exception are updated together.

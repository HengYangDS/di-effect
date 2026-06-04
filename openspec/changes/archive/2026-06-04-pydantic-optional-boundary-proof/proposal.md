# Proposal: Pydantic Optional Boundary Proof

---

## Why

The optional Pydantic boundary already has an authority, lock-family checks, and promotion gates.
The remaining risk is narrower: a `profile_floor_exception` can outlive the vendor cap that made it
necessary, or claim a vendor cap without the matching dependency being locked in the same optional
profile. That turns a bounded exception into a stale permission surface.

This batch closes that residual gap without reopening the decision to keep Pydantic optional and
without duplicating the prior optional Pydantic boundary proof.

## What Changes

In scope:

- Require each declared Pydantic profile floor exception to remain active: the matching profile lock
  must still pin Pydantic below the base floor.
- Require the exception dependency named in policy to be present in the same matching profile lock.
- Report exceptions whose allowed Pydantic prefix no longer matches the matching profile lock.
- Preserve the existing base-floor, profile-family, retired-lane, owner-extra, and promotion-gate
  checks.

Out of scope:

- Promoting Pydantic into mandatory runtime dependencies.
- Changing optional requirement profile membership.
- Migrating additional CLI commands to Cyclopts.
- Updating lockfiles solely to chase the current governance profile vendor cap.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=optional-pydantic-exceptions; reuse=extend; change=profile floor
  exceptions must prove that the lower Pydantic pin is still active, dependency-backed, and tied to
  the matching optional profile lock.

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/optional_dependencies.py
    ```

  - `tests/unit/di_effect_tooling/repo/test_optional_dependencies_policy.py`
  - `openspec/specs/runtime-readiness/spec.md`

- Operational risk:

  - A future resolver update that lifts a profile lock to the base Pydantic floor will now fail
    until the stale `profile_floor_exception` is removed from policy.

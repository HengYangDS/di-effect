# Harden Pytest Repo Root Env Isolation

## Summary

Make shared pytest setup clear ambient `DI_EFFECT_REPO_ROOT` so unit tests that build temporary
repository roots are not affected by hosted CI command-plane environment.

## Why

- Hosted CI exports `DI_EFFECT_REPO_ROOT` for command execution.
- Pytest temp directories live under the checkout's `var/` tree in CI.
- Cache-path tests that intentionally patch `repo_root()` to a temporary root must not inherit the
  outer checkout root unless the test declares it.

## What Changes

- Clear `DI_EFFECT_REPO_ROOT` in the shared autouse pytest environment-isolation fixture.
- Keep tests that need declared repo-root behavior responsible for setting the variable explicitly.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=pytest-repo-root-env-isolation; reuse=extend; change=pytest environment
  isolation clears ambient repository-root authority before each unit test;
  facet:lifecycle=validation; facet:surface=test

## Impact

- Hosted portability jobs no longer route temporary test cache paths through the outer checkout
  root.
- Runtime behavior remains unchanged outside pytest.

# Design: hook-runtime-test-env-isolation-20260606

## Reuse Decision

Reuse the existing changed-test runtime env builder. The failure came from delegated pytest
subprocesses inheriting a hook-only control marker, not from the hook interpreter guard or the
githook test itself.

## Implementation

- Add `DI_EFFECT_HOOK_RUNTIME_REEXEC` to the changed-test subprocess env strip names.
- Keep `DI_EFFECT_PYTHON` binding unchanged so delegated tests still run under the current managed
  Python runtime.
- Add a focused unit test at the env-builder boundary rather than teaching the githook interpreter
  test to compensate for hook parent process state.

## Risk

The scrub is intentionally narrow. It removes only the marker that prevents recursive hook
re-execution and does not remove normal runtime bindings required by the test runner.

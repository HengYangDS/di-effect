# Proposal

## Why

`ScopeTeardown.close` runs every entered teardown and keeps each failure for the end. Its
`_exit` catches `Exception` only. When one teardown raises a `BaseException`, such as a
`KeyboardInterrupt` that arrives inside it, the stack still runs the other exits, and their
ordinary failures are recorded, but `close` propagates the `BaseException` alone: the recorded
failures are neither raised nor cleared. The caller sees no trace of the teardowns that failed,
and the object keeps failures that a later `close` would raise as if they had just happened.

## What Changes

- `ScopeTeardown` never loses what a teardown raised: when a teardown raises a `BaseException`,
  the others still run, the interrupt leaves as itself, and every other exception the teardowns
  raised follows it once in its context chain; the record is cleared.
- The exception the caller was handling when cleanup began reaches the caller as it was.
- A new requirement states the rule, with six scenarios bound to six unit tests.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core-runtime`: one requirement is added, `Interrupted Cleanup Keeps Every Failure`; what an
  ordinary failure, or several, raise does not change.

## Impact

- `packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py`: `close`, `_exit` and the
  record between them.
- `tests/unit/di_effect_core/test_scope_teardown.py`: six tests.
- `docs/decisions/dr-0005-scope-abstraction.md`: the rule, as version 2.5.
- `docs/architecture/lifecycle-and-diagnostics.md`: the rule, in the scope model.
- Out of scope: how a consumer handles a `BaseException` other than the recorded teardowns; no
  other exception path of the scope changes.

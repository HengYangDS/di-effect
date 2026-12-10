# Proposal

## Why

`ScopeManager.version_transition` closes the scopes an injector's lifecycle retires through one
outer `ExitStack`: each retired `ScopeTeardown.close` becomes a callback of that stack. An exit
stack keeps only the last exception its callbacks raise, and attaches nothing when nothing was
pending. Measured on Python 3.14.11 with two retired scopes, the older one's teardown raising an
interrupt and the newer one's an ordinary error, a transition raised the interrupt alone, with no
context and with the error lost; with the transition's body raising, the interrupt was lost as
well and the body's exception came out unadorned. A transition that retires several scopes today
reports one failure of one of them and hides the rest.

## What Changes

- A version transition closes every scope it retired by the rule `ScopeTeardown.close` already
  states: every teardown runs, the last interrupt leaves as itself, the other exceptions follow it
  in its context chain, and the exception the caller was handling ends that chain unchanged.
- The rule moves into one function in `scope/runtime/teardown.py` that both the scope and the
  transition call, so the two call sites cannot drift.
- The requirement `Interrupted Cleanup Keeps Every Failure` gains the transition clause and two
  scenarios.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core-runtime`: `Interrupted Cleanup Keeps Every Failure` also covers the scopes a version
  transition retires, and adds two scenarios bound to two unit tests.

## Impact

- `packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py`: the raising of a record
  becomes one function; `ScopeTeardown.close` calls it, and `close_all` closes several scopes by it.
- `packages/di-effect-core/src/di_effect_core/scope/manager.py`: `version_transition` calls
  `close_all` instead of an outer `ExitStack`.
- `tests/unit/di_effect_core/test_scope_teardown.py`: two tests for the transition and one that a
  transition which retires nothing raises nothing.
- `docs/decisions/dr-0005-scope-abstraction.md`: version 2.6 states that a transition closes the
  scopes it retires by the same rule.
- `docs/architecture/lifecycle-and-diagnostics.md`: the scope model's paragraph, likewise.
- Out of scope: which scopes a transition retires and when; the teardown rule inside one scope is
  unchanged.

# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. Two places end scope teardowns:
`ScopeTeardown.close` (one scope) and `ScopeManager.version_transition` (the scopes an injector's
registry change or release retires, `packages/di-effect-core/src/di_effect_core/scope/manager.py`).
The second currently builds its own exception story out of an outer `ExitStack`, and that story is
wrong: an exit stack keeps only the last exception its callbacks raised.

## Goals / Non-Goals

**Goals:**

- One rule for how a cleanup reports failures, at both call sites.
- The transition's failures reach the caller whatever the body did: raised, returned, or raised
  while the caller was handling something.

**Non-Goals:**

- Changing when a transition retires scopes, or which scopes it retires.
- Changing the rule inside one scope; the transition inherits it.

## Decisions

### D1 — The rule lives in one function, `raise_failures`

`ScopeTeardown.close` ends with the record-to-exception step: filter the caller's exception,
split ordinary failures from interrupts, build one failure or an `ExceptionGroup`, raise the last
interrupt through `_raise_chained` with the rest following. That step becomes
`raise_failures(raised, pending)`, and `close` calls it after it has taken its record.

### D2 — A transition closes its scopes through `close_all`

`close_all(teardowns, pending)` closes the scopes it is given in that order, catching what each
`close` raises into one record, and raises the record through the same `_raise_failures`. The
transition passes them newest first, as the exit stack ran them, so a teardown registered later
still runs earlier. An interrupt in the older scope therefore leaves as itself, with the newer
scope's failure after it, as `close` gives it for two teardowns in one scope. Python's own nested
`with` statements would raise the newer failure instead, with the older interrupt as its context;
the scope rule is the one this repository states, and a caller's `except KeyboardInterrupt` must
still match.

The transition reads `sys.exception()` itself before closing, so a body that raised ends the
chain. A generator's `finally` runs with the body's exception on its way out; reading it there is
what `close` already does for a scope.

`close_all` belongs to `teardown.py` rather than to `manager.py`: the module owns how teardowns
end, and the manager should not know the shape of a failure record.

## Risks / Trade-offs

- The failure a transition raises changes shape: where it raised one exception, it now raises
  that exception with the others in its context, or an `ExceptionGroup` when several ordinary
  failures met no interrupt. Nothing in the repository depends on the old shape; the new shape has
  tests.
- A scope whose `close` was already called inside the body is not closed twice: `close_all` takes
  each teardown once from `_retired_teardowns`, which the transition already empties.

## Review

Pending.

DR-0005, which owns how a scope reports teardown failures, gains these decisions as version 2.6.

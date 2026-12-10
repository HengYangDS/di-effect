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

### D1 — The rule lives in one function, `_raise_failures`

`ScopeTeardown.close` ends with the record-to-exception step: filter the caller's exception,
split ordinary failures from interrupts, build one failure or an `ExceptionGroup`, raise the last
interrupt through `_raise_chained` with the rest following. That step becomes
`_raise_failures(raised, pending)`, and `close` calls it after it has taken its record.

### D2 — A transition closes its scopes through `close_all`

`close_all(teardowns, pending)` closes the scopes it is given in that order, catching what each
`close` raises into one record, and raises the record through the same `_raise_failures`. The
transition passes them newest first, as the exit stack ran them, so a teardown registered later
still runs earlier. An interrupt in the older scope therefore leaves as itself, with the newer
scope's failure after it, as `close` gives it for two teardowns in one scope. Python's own nested
`with` statements would raise the newer failure instead, with the older interrupt as its context;
the scope rule is the one this repository states, and a caller's `except KeyboardInterrupt` must
still match.

The transition reads `sys.exception()` in its own `finally`, immediately before closing, so the
exception a raising body sends on its way out ends the chain. Reading it before the `yield` would
be wrong: a `@contextmanager` generator runs that half inside `__enter__`, where `sys.exception()`
is either nothing or whatever handler the caller entered the transition in, never the body's
exception, because the body has not run yet. Measured on Python 3.14.11: entered inside an
`except` block, the pre-yield read returned that block's exception, and the `finally` returned the
body's. With the pre-yield read, two retired scopes raising an interrupt and a failure under a
raising body produced an interrupt whose chain met the caller's exception in its middle
(`interrupt → caller → failure`) and never at its end; the test
`test_a_transition_ends_its_interrupt_chain_at_the_callers_exception` fails on it.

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

An independent review found nine things. Two blocked the change and were answered in code before
the archive; the rest confirmed the design or were answered in the tests.

1. **`sys.exception()` was read before the `yield`.** A `@contextmanager` generator runs that half
   inside `__enter__`, before the body, so the read returned nothing or the handler the caller
   entered the transition in, never the body's exception. Measured: with the pre-yield read, two
   retired scopes raising an interrupt and a failure under a raising body gave
   `interrupt → caller → failure`, the caller's exception in the middle of the chain, where a
   chain that nested `with` statements build ends at it. Answered in code: the read moved into the
   `finally`, immediately before `close_all`, and
   `test_a_transition_ends_its_interrupt_chain_at_the_callers_exception` binds it.
2. **The caller's-exception filter was dead at this call site.** With the pre-yield read, the
   `pending` handed to `close_all` never matched a retired teardown's exception, so the requirement
   was met by CPython's own chaining rather than by the rule. Answered by the same change, and
   `test_a_transition_drops_a_retired_teardowns_raise_of_the_callers_exception` fails when the
   filter is removed.
3. The ordering `retired[::-1]` matches the old `ExitStack` (oldest retired first, newest-first
   passed in, `_retired_teardowns` appended oldest first), and the two-scope rule matches the
   two-teardown rule: both take the interrupt that ran last. Confirmed, no change.
4. A retired teardown is closed once; `_raise_chained`'s `seen` set keeps the chain from looping
   when two scopes raise one exception object. Confirmed, no change.
5. `_raise_failures` is a faithful extraction: the suite passes unchanged, and a scratch copy of
   the pre-change code fails exactly the two original transition tests and no others. Confirmed.
6. No caller of `version_transition` catches a specific exception around it or reads `__context__`.
   Confirmed by reading the five call sites.
7. **Test gaps.** No test covered an interrupt in the newest retired scope, an interrupt chain
   under a raising body, or a retired teardown raising the caller's own exception. Answered by
   three tests, each with its scenario in the delta.
8. The `CHANGELOG.md`, DR-0005 and architecture entries state what the code does. Confirmed.

The design's first paragraph on the `pending` read was the over-claim finding 1 named, and is
rewritten above.

DR-0005, which owns how a scope reports teardown failures, gains these decisions as version 2.6.

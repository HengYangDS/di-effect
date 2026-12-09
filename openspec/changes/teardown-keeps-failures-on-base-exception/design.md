# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. `ScopeTeardown`
(`packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py`) is the one place every
scope ends its declared teardowns: the request scope, each session binding and the singleton cache
each hold one. DR-0005 (version 2.4) fixes how it reports failures: one failure is raised as it
is, several as one `ExceptionGroup`. That rule covers ordinary errors; it says nothing of a
`BaseException`, and today such an exception drops every failure recorded beside it.

`close` usually runs while another exception is already on its way out: the request scope calls it
in a `finally` (`scope/runtime/active.py`), and `ScopeManager.version_transition` registers it on
an exit stack inside a `finally`. Whatever `close` raises is therefore raised while the caller
handles an exception, which Python would otherwise write into the context of what is raised.

## Goals / Non-Goals

**Goals:**

- A cleanup interrupted by a `BaseException` raises that exception, and every other exception the
  teardowns raised reaches the caller with it.
- The exception the caller was handling reaches the caller as it was.
- Nothing recorded outlives the `close` that recorded it.

**Non-Goals:**

- Converting a `BaseException`: the interrupt still leaves as itself.
- Changing what an ordinary failure, or several, raise.

## Decisions

### D1 — Each exit keeps what it raised, whatever its class

`_exit` records every exception a teardown raises, a `BaseException` included, and `close` raises
them once the stack has run every exit. Letting the interrupt pass through the stack, and attaching
the failures where `close` catches it, would not be enough: `ExitStack` keeps only the last
exception its exits raise when they were registered through `callback`, so of two interrupts the
first is lost before `close` sees anything (measured on Python 3.14.10: two raising callbacks
propagate the second with no context). Deferring the interrupt to the end of the stack does not
change when it leaves: `ExitStack` also runs every exit before raising.

`_exit` is the stack's only callback and raises nothing, so a teardown's exception never escapes
the stack. An exception delivered between two exits does: it lands in `ExitStack.__exit__`'s own
loop, outside `_exit`. `close` adds it to the same record in a `try`, and a `finally` takes the
record out of the object before anything is raised, so a second `close` raises nothing left over.
The window left open is one bytecode, which Python offers no way to close.

### D2 — The last interrupt leaves as itself

A `KeyboardInterrupt` or `SystemExit` propagates unchanged, so that a caller's
`except KeyboardInterrupt` still matches. This follows the standard library: an
`asyncio.TaskGroup` waits for its other tasks and then re-raises such an exception itself, not
inside a group. Of several, the last raised leaves, as the outermost of nested `with` statements
would. Alternatives: a `BaseExceptionGroup` that holds the interrupt and the failures (it would
stop matching `except KeyboardInterrupt`), or raising the failures and dropping the interrupt (it
would swallow a request to stop).

### D3 — An interrupt outranks a failure raised after it

Teardowns run last first, so a teardown entered before the interrupting one fails after it. Nested
`with` statements would raise that later failure, with the interrupt as its context. `close`
raises the interrupt instead: a caller that asked to stop must see the stop, and its
`except KeyboardInterrupt` must still match. The later failure travels with the interrupt like
every other.

### D4 — The rest follow it in the chain nested `with` statements build

The earlier interrupts, newest first, and then the failures in the form DR-0005 gives them follow
the raised interrupt in its context chain, where Python puts the exceptions that were being handled
when another was raised; a traceback prints each with its own traceback. The chain has the shape
nested `with` statements give it: each exception keeps the context it was raised with, and the
next is linked where that context reaches the exception the caller was handling, or where it ends.
The failures come after the interrupts rather than in the order raised, so that they keep
DR-0005's form, one as itself and several as one group. An exception already in the chain, such as
one object that two teardowns raised, is linked once, so the chain cannot loop.

Alternatives: a note on the interrupt, which keeps the messages but loses the tracebacks; and
appending the rest at the end of the interrupt's existing chain, the first form of this Change.
Review showed that under a pending exception that end lies past the caller's exception, so the
append wrote on it, could loop the chain, and lost failures from the printed traceback.

### D5 — The exception the caller was handling is not written on

`close` reads that exception with `sys.exception()` before the exits run, and the chain it builds
ends there without changing it. A plain `raise` of the interrupt would replace the interrupt's
context with that exception and drop the chain, so `close` raises the interrupt inside a handler of
its own, puts the chain back, and re-raises; this is how `ExitStack` keeps the chains its own exits
raise. A teardown that raises that very exception adds nothing: it is already on its way out, and
recording it would put it in the chain twice.

DR-0005, which owns how a scope reports teardown failures, gains these decisions as version 2.5.

## Risks / Trade-offs

- A reader of the interrupt's traceback sees the other exceptions above it, under "During
  handling of the above exception"; Python offers no wording for "beside". The tests fix the form,
  and the docstring of `close` states it.
- `_exit` now catches `BaseException`. A teardown cannot stop cleanup by raising one; it never
  could, since `ExitStack` ran every exit regardless.
- The chain is built by assigning `__context__`, which Python allows but rarely needs. The tests
  read the whole chain, under a pending exception and without one, so a change in how Python links
  contexts fails them.

## Review

An independent review found four things, all answered before the archive:

1. The record was taken only after `ExitStack.__exit__` returned, so an interrupt delivered
   between two exits left it behind and a later `close` raised it. Answered in code: the `try`
   above, bound by `test_an_exception_delivered_while_the_stack_runs_joins_the_record`.
2. DR-0005's sentence read as a rule for every teardown a process holds, but `version_transition`
   in `scope/manager.py` closes the retired scopes through one outer `ExitStack`, which keeps
   only the last exception and chains nothing when nothing was pending: measured with two scopes,
   one interrupt each and one failure, the propagated interrupt carried no context and the other
   two exceptions were lost. Answered by scoping the sentence to one scope and by the follow-up
   below.
3. No `CHANGELOG.md` entry. Answered under `Unreleased` → `Fixed`.
4. One line of the architecture page ran past the paragraph's wrap width. Answered by rewrapping
   it.

Follow-up, outside this Change: `ScopeManager.version_transition` should close the retired
teardowns through the same record `close` keeps. Next action is a Change with its own tests for
that call site; the architecture owner holds it, and it is reviewed on 2026-12-16.

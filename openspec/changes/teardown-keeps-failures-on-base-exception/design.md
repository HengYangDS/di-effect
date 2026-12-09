# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. `ScopeTeardown`
(`packages/di-effect-core/src/di_effect_core/scope/runtime/teardown.py`) is the one place every
scope ends its declared teardowns: the request scope, each session binding and the singleton cache
each hold one. DR-0005 (version 2.4) fixes how it reports failures: one failure is raised as it
is, several as one `ExceptionGroup`. That rule covers ordinary errors; it says nothing of a
`BaseException`, and today such an exception drops every failure recorded beside it.

## Goals / Non-Goals

**Goals:**

- A cleanup interrupted by a `BaseException` raises that exception, and every other exception the
  teardowns raised reaches the caller with it.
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

### D2 — The last interrupt leaves as itself

A `KeyboardInterrupt` or `SystemExit` propagates unchanged, so that a caller's
`except KeyboardInterrupt` still matches. This follows the standard library: an
`asyncio.TaskGroup` waits for its other tasks and then re-raises such an exception itself, not
inside a group. Of several, the last raised leaves, as the outermost of nested `with` statements
would. Alternatives: a `BaseExceptionGroup` that holds the interrupt and the failures (it would
stop matching `except KeyboardInterrupt`), or raising the failures and dropping the interrupt (it
would swallow a request to stop).

### D3 — The rest become its context

The earlier interrupts, newest first, and then the failures in the form DR-0005 gives them are put
at the end of the raised interrupt's context chain, where Python puts the exceptions that were
pending when another was raised; a traceback then prints each with its own traceback. The chain is
walked to its end, so a context the interrupt already had is kept; a chain that loops is left as
it is. Alternative: a note on the interrupt, which keeps the messages but loses the tracebacks.
`close` takes the record out of the object first, so a second `close` raises nothing left over.

DR-0005, which owns how a scope reports teardown failures, gains these three decisions as version
2.5.

## Risks / Trade-offs

- A reader of the interrupt's traceback sees the other exceptions above it, under "During
  handling of the above exception"; Python offers no wording for "beside". The tests fix the form,
  and the docstring of `close` states it.
- `_exit` now catches `BaseException`. A teardown cannot stop cleanup by raising one; it never
  could, since `ExitStack` ran every exit regardless.

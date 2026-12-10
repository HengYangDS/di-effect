"""Scope teardown: the context managers a scope entered, exited in reverse order.

Responsibility: End the instances whose providers declare a teardown, the same way for every scope,
and report what they raised in one form, whether one scope ends or a version transition retires
several.
Usage: A request scope, a session binding and the singleton cache each hold one ScopeTeardown;
`close_all` ends the ones a transition retired.
Boundary: Exits only what it entered; knows nothing of keys, registrations or hooks. An enter that
finishes after the scope ended, as one in a worker thread can, exits at once.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import threading
from collections.abc import Callable
from collections.abc import Sequence
from contextlib import AbstractContextManager
from contextlib import ExitStack
from typing import NoReturn

import attrs

from di_effect_core.exceptions.configuration.violation import ContractError

# ============================================================================
# Public API
# ============================================================================


def _no_initialization(_value: object) -> None:
    """Leave an entered value as it is."""


@attrs.frozen
class DeclaredTeardown:
    """What a provider with a teardown returns: the context manager that yields the instance.

    ``initialize`` runs on the yielded value after its exit is registered, so the scope still exits
    it when ``initialize`` fails.
    """

    context: AbstractContextManager[object]
    initialize: Callable[[object], None] = _no_initialization


class ScopeTeardown:
    """The teardowns of one scope, run in reverse order of entry when the scope ends."""

    def __init__(self) -> None:
        """Start with nothing entered."""
        self._stack = ExitStack()
        self._raised: list[BaseException] = []
        self._lock = threading.Lock()
        self._closed = False

    def enter(self, declared: DeclaredTeardown) -> object:
        """Enter a declared teardown and return its value; only an entered one is ever exited.

        Raises:
            ContractError: The scope ended while the teardown was entered; it has been exited.
        """
        context = declared.context
        value = context.__enter__()
        with self._lock:
            if not self._closed:
                self._stack.callback(self._exit, context)
                return value
        context.__exit__(None, None, None)
        raise ContractError("The scope ended before its instance was entered; it was torn down")

    def close(self) -> None:
        """Exit every entered teardown, last first; raise one failure itself, several as a group.

        A teardown that raises a ``BaseException``, such as ``KeyboardInterrupt``, still lets the
        others run. The last such exception is raised itself, even when an ordinary failure is
        raised after it, and the other exceptions follow it in its context, as nested ``with``
        statements would chain them. A teardown that raises the exception the caller is handling
        adds nothing: that exception is already on its way out.
        """
        with self._lock:
            self._closed = True
        pending = sys.exception()
        try:
            self._stack.close()
        except BaseException as escaped:  # noqa: BLE001 - it joins the record and is raised below.
            self._raised.append(escaped)
        finally:
            raised, self._raised = self._raised, []
        _raise_failures(raised, pending)

    def _exit(self, context: AbstractContextManager[object]) -> None:
        """Exit one teardown with no exception, keeping what it raised for close.

        An exit stack keeps only the last exception its exits raise, so each is kept here. This
        is the stack's only callback, and it raises nothing, so a teardown's exception never
        escapes the stack; an exception delivered while the stack runs is added by ``close``.
        """
        try:
            context.__exit__(None, None, None)
        except BaseException as exc:  # noqa: BLE001 - every teardown runs; close raises them all.
            self._raised.append(exc)


def close_all(teardowns: Sequence[ScopeTeardown], pending: BaseException | None) -> None:
    """Close several scopes in order, every one of them, and raise their failures by one rule.

    A version transition closes the scopes it retires here, so that one scope and several report
    failures the same way. ``pending`` is the exception the caller was handling, which ends the
    chain; ``None`` when there is none.
    """
    raised: list[BaseException] = []
    for teardown in teardowns:
        try:
            teardown.close()
        except BaseException as exc:  # noqa: BLE001 - every scope closes; they are raised below.
            raised.append(exc)
    _raise_failures(raised, pending)


# ============================================================================
# Private Helpers
# ============================================================================


def _raise_failures(raised: Sequence[BaseException], pending: BaseException | None) -> None:
    """Raise what a cleanup recorded, in the one form every scope and transition uses.

    An exception that is the one the caller is handling adds nothing. One ordinary failure is
    raised itself, several as one ``ExceptionGroup``; the last interrupt leaves as itself, with
    the others and then the failure following it in its context chain, which ends at ``pending``.
    """
    raised = [exc for exc in raised if exc is not pending]
    failures = [exc for exc in raised if isinstance(exc, Exception)]
    interrupts = [exc for exc in raised if not isinstance(exc, Exception)]
    failure = failures[0] if len(failures) == 1 else None
    if len(failures) > 1:
        failure = ExceptionGroup("scope teardown failed", failures)
    if interrupts:
        following = interrupts[-2::-1]
        if failure is not None:
            following.append(failure)
        _raise_chained(interrupts[-1], following, pending)
    if failure is not None:
        raise failure


def _raise_chained(
    first: BaseException, following: Sequence[BaseException], pending: BaseException | None
) -> NoReturn:
    """Raise ``first`` itself, with ``following`` in its context chain, ending at ``pending``.

    The chain is the one nested ``with`` statements build: each exception keeps the context it
    was raised with, and the next is linked where that context reaches ``pending``, the exception
    the caller is handling, which ends the chain and is never written on. An exception already in
    the chain is not linked again, so the chain cannot loop.
    """
    seen = {id(first)}
    tail = _tail(first, pending, seen)
    for exception in following:
        if id(exception) not in seen:
            seen.add(id(exception))
            tail.__context__ = exception
            tail = _tail(exception, pending, seen)
    tail.__context__ = pending
    context = first.__context__
    try:
        raise first
    except BaseException:
        first.__context__ = context  # A raise writes the exception being handled here.
        raise


def _tail(exception: BaseException, pending: BaseException | None, seen: set[int]) -> BaseException:
    """Return the end of ``exception``'s chain before ``pending``; add each it visits."""
    while (context := exception.__context__) is not None:
        if context is pending or id(context) in seen:
            break
        exception = context
        seen.add(id(exception))
    return exception

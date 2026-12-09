"""Scope teardown: the context managers that one scope entered, exited in reverse order.

Responsibility: End the instances whose providers declare a teardown, the same way for every scope.
Usage: A request scope, a session binding and the singleton cache each hold one ScopeTeardown.
Boundary: Exits only what it entered; knows nothing of keys, registrations or hooks. An enter that
finishes after the scope ended, as one in a worker thread can, exits at once.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
from collections.abc import Callable
from contextlib import AbstractContextManager
from contextlib import ExitStack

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
        others run. The last such exception is raised itself, with the earlier ones and then the
        failures as its context.
        """
        with self._lock:
            self._closed = True
        self._stack.close()
        raised, self._raised = self._raised, []
        failures = [exc for exc in raised if isinstance(exc, Exception)]
        interrupts = [exc for exc in raised if not isinstance(exc, Exception)]
        failure = failures[0] if len(failures) == 1 else None
        if len(failures) > 1:
            failure = ExceptionGroup("scope teardown failed", failures)
        if interrupts:
            last = interrupts[-1]
            for earlier in (*reversed(interrupts[:-1]), failure):
                if earlier is not None:
                    _append_context(last, earlier)
            raise last
        if failure is not None:
            raise failure

    def _exit(self, context: AbstractContextManager[object]) -> None:
        """Exit one teardown with no exception, keeping what it raised for close.

        An exit stack keeps only the last exception its exits raise, so each is kept here.
        """
        try:
            context.__exit__(None, None, None)
        except BaseException as exc:  # noqa: BLE001 - every teardown runs; close raises them all.
            self._raised.append(exc)


# ============================================================================
# Private Helpers
# ============================================================================


def _append_context(exception: BaseException, context: BaseException) -> None:
    """Put ``context`` at the end of ``exception``'s context chain, unless the chain holds it.

    A chain that loops is left as it is.
    """
    tail, seen = exception, {id(exception)}
    while tail.__context__ is not None and id(tail.__context__) not in seen:
        tail = tail.__context__
        seen.add(id(tail))
    if tail.__context__ is None and id(context) not in seen:
        tail.__context__ = context

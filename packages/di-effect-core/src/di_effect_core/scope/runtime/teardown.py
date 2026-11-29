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
        self._failures: list[Exception] = []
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
        """Exit every entered teardown, last first; raise one failure itself, several as a group."""
        with self._lock:
            self._closed = True
        self._stack.close()
        failures, self._failures = self._failures, []
        if len(failures) == 1:
            raise failures[0]
        if failures:
            raise ExceptionGroup("scope teardown failed", failures)

    def _exit(self, context: AbstractContextManager[object]) -> None:
        """Exit one teardown with no exception, keeping its failure for close."""
        try:
            context.__exit__(None, None, None)
        except Exception as exc:  # noqa: BLE001 - every teardown runs; close raises the failures.
            self._failures.append(exc)

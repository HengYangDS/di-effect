"""Scope state and context helpers.

Responsibility: Manage context-local scope storage and cleanup so ScopeManager stays focused.
Usage: Internal helpers used by scope modules.
Boundary: No injector resolution or registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
import logging
from contextlib import contextmanager
from contextlib import suppress
from typing import Any
from typing import Iterator
from typing import Optional

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.concurrency.asyncio import get_event_loop_safe
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.identity import key_id
from di_effect_core.scope.context import SCOPE_MISSING
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

# Scope cleanup boundary: narrower than DEFAULT_SAFE_EXCEPTIONS to avoid
# swallowing OSError/ArithmeticError during resource disposal.
_SCOPE_CLEANUP_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_DISPOSE_CATCH_EXCEPTIONS = (ContractError, *_SCOPE_CLEANUP_EXCEPTIONS)

# ============================================================================
# Private Helpers
# ============================================================================


@attrs.mutable
class _SessionState:
    """Mutable session state shared across bound contexts.

    Attributes:
        scope (ScopeContext): Stored scope.
        scope_id (object): Stored scope id.
    """

    scope: ScopeContext
    scope_id: object


def _build_session_state(
    parent_state: Optional[_SessionState],
    bindings: Any,
) -> _SessionState:
    """Build a new session state with optional parent scope.

    Args:
        parent_state (Optional[_SessionState]): Input parent state.
        bindings (Any): Input bindings.

    Returns:
        _SessionState: Computed result.
    """
    parent_scope = parent_state.scope if parent_state is not None else None
    scope_context = ScopeContext(_parent=parent_scope)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    return _SessionState(scope=scope_context, scope_id=object())


def _current_request_scope_id() -> Optional[object]:
    """Return the current request scope token, if any.

    Returns:
        Optional[object]: Computed result.
    """
    token = _current_request_id.get()
    if token is None:
        return None
    return token


def _current_session_scope_id() -> Optional[object]:
    """Return the current session scope token, if any.

    Returns:
        Optional[object]: Computed result.
    """
    state = _current_session_scope.get()
    if state is None:
        return None
    return state.scope_id


def _create_waiter() -> asyncio.Future:
    """Create a new asyncio Future for in-flight resolution tracking.

    Returns:
        asyncio.Future: Computed result.
    """
    return get_event_loop_safe().create_future()


def _fail_waiter(waiter: asyncio.Future, exc: BaseException) -> None:
    """Resolve a waiter with failure or cancellation.

    Args:
        waiter (asyncio.Future): Input waiter.
        exc (BaseException): Input exc.
    """
    if waiter.done():
        return
    if isinstance(exc, asyncio.CancelledError):
        waiter.cancel()
        return
    waiter.set_exception(exc)
    with suppress(asyncio.CancelledError):
        waiter.exception()


@contextmanager
def _enter_scope_context(
    current_var: contextvars.ContextVar,
    **bindings: Any,
) -> Iterator[Any]:
    """Return enter scope context.

    Args:
        current_var (contextvars.ContextVar): Input current var.
        **bindings (Any): Input bindings.

    Yields:
        Any: Computed result.
    """
    parent = current_var.get()
    scope_context = ScopeContext(_parent=parent)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    token = current_var.set(scope_context)
    request_id_token = None
    if current_var is _current_request_scope:
        request_id_token = _current_request_id.set(object())
    try:
        yield scope_context
    finally:
        current_scope = current_var.get()
        current_var.reset(token)
        if request_id_token is not None:
            _current_request_id.reset(request_id_token)
        if current_scope is not None:
            _dispose_instances(current_scope)


def _get_scoped_instance(current_var: contextvars.ContextVar, dep_key: DepKey) -> Any:
    """Return scoped instance or SCOPE_MISSING when not found.

    Args:
        current_var (contextvars.ContextVar): Input current var.
        dep_key (DepKey): Input dep key.

    Returns:
        Any: Computed result.
    """
    current_scope = current_var.get()
    if current_scope is None:
        return SCOPE_MISSING
    if current_var is _current_session_scope:
        return current_scope.scope._get_raw(dep_key)  # pylint: disable=protected-access
    return current_scope._get_raw(dep_key)  # pylint: disable=protected-access


def _raw_request_getter(dep_key: DepKey) -> Any:
    """Internal getter returning SCOPE_MISSING (not None) for cache checks.

    Args:
        dep_key (DepKey): Input dep key.

    Returns:
        Any: Computed result.
    """
    return _get_scoped_instance(_current_request_scope, dep_key)


def _raw_session_getter(dep_key: DepKey) -> Any:
    """Internal getter returning SCOPE_MISSING (not None) for cache checks.

    Args:
        dep_key (DepKey): Input dep key.

    Returns:
        Any: Computed result.
    """
    return _get_scoped_instance(_current_session_scope, dep_key)


def _set_scoped_instance(
    current_var: contextvars.ContextVar,
    dep_key: DepKey,
    instance: Any,
    error_message: str,
) -> None:
    """Return set scoped instance.

    Args:
        current_var (contextvars.ContextVar): Input current var.
        dep_key (DepKey): Input dep key.
        instance (Any): Input instance.
        error_message (str): Input error message.

    Raises:
        InvalidScopeError: Raised when the operation fails.
    """
    current_scope = current_var.get()
    if current_scope is None:
        raise InvalidScopeError(error_message)
    if current_var is _current_session_scope:
        current_scope.scope = current_scope.scope.set(dep_key, instance)
        return
    current_var.set(current_scope.set(dep_key, instance))


def _require_scope(current_var: contextvars.ContextVar, error_message: str) -> None:
    """Require active scope before creating instances.

    Args:
        current_var (contextvars.ContextVar): Input current var.
        error_message (str): Input error message.

    Raises:
        InvalidScopeError: Raised when the operation fails.
    """
    if current_var.get() is None:
        raise InvalidScopeError(error_message)


def _dispose_instance(instance: Any) -> None:
    """Dispose a scoped instance.

    Priority: __exit__ > close. When __exit__ is present it is called with
    ``(None, None, None)`` (normal exit) and ``close`` is skipped.

    Args:
        instance (Any): Input instance.

    Raises:
        ContractError: When cleanup fails (caller decides whether to continue).
    """
    exit_ = getattr(instance, '__exit__', None)
    if callable(exit_):
        try:
            exit_(None, None, None)
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            _logger.debug(
                'Scope cleanup __exit__ failed for %s', type(instance).__name__, exc_info=True
            )
            raise ContractError(f'Scope cleanup failed: {exc}') from exc
        return
    close = getattr(instance, 'close', None)
    if callable(close):
        try:
            close()
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            _logger.debug(
                'Scope cleanup close() failed for %s', type(instance).__name__, exc_info=True
            )
            raise ContractError(f'Scope cleanup failed: {exc}') from exc


def _dispose_instances(scope_context: ScopeContext) -> None:
    """Dispose all scoped instances (best-effort).

    Continues disposing remaining instances when one fails, then raises
    a ContractError summarising all failures.

    Args:
        scope_context (ScopeContext): Input scope context.

    Raises:
        ContractError: If one or more instance cleanups fail.
    """
    items = sorted(scope_context._instances.items(), key=lambda item: key_id(item[0]))
    errors = []
    for dep_key, instance in items:
        try:
            _dispose_instance(instance)
        except _DISPOSE_CATCH_EXCEPTIONS as exc:
            errors.append((dep_key, exc))
    if errors:
        summary = '; '.join(f'{key_id(k)}: {e}' for k, e in errors)
        raise ContractError(f'Scope cleanup failed for {len(errors)} instance(s): {summary}')


# ============================================================================
# Module State
# ============================================================================

_logger = logging.getLogger(__name__)
_current_request_scope: contextvars.ContextVar[Optional[ScopeContext]] = contextvars.ContextVar[
    Optional[ScopeContext]
]('_request_scope', default=None)
_current_request_id: contextvars.ContextVar[Optional[object]] = contextvars.ContextVar[
    Optional[object]
]('_request_scope_id', default=None)
_current_session_scope: contextvars.ContextVar[Optional[_SessionState]] = contextvars.ContextVar[
    Optional[_SessionState]
]('_session_scope', default=None)

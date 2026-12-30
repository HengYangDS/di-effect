"""Active scope binding helpers.

Responsibility: manage request/session contextvars and scope activation lifecycles.
Usage: import when entering request scopes, binding sessions, or reading active scope ids.
Boundary: active binding orchestration only; no instance mutation or waiter logic.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
from collections.abc import Generator
from contextlib import contextmanager
from typing import cast

import attrs

from di_effect_core.keys.core import NameKey
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.runtime.session import SessionScopeBinding

# ============================================================================
# Types and Constants
# ============================================================================


@attrs.mutable
class RequestScopeBinding:
    """Mutable request binding shared across the asyncio task tree."""

    scope: ScopeContext


REQUEST_SCOPE_CONTEXT_VAR = cast(
    "contextvars.ContextVar[RequestScopeBinding | None]",
    contextvars.ContextVar(
        "_request_scope",
        default=None,
    ),
)
SESSION_SCOPE_BINDING_VAR = cast(
    "contextvars.ContextVar[SessionScopeBinding | None]",
    contextvars.ContextVar(
        "_session_scope",
        default=None,
    ),
)
_REQUEST_SCOPE_ID_VAR = cast(
    "contextvars.ContextVar[object | None]",
    contextvars.ContextVar(
        "_request_scope_id",
        default=None,
    ),
)

# ============================================================================
# Public API
# ============================================================================


def current_request_scope_id() -> object | None:
    """Return the current request scope token, if any."""
    token = _REQUEST_SCOPE_ID_VAR.get()
    if token is None:
        return None
    return token


def current_session_scope_id() -> object | None:
    """Return the current session scope token, if any."""
    binding = SESSION_SCOPE_BINDING_VAR.get()
    if binding is None:
        return None
    return binding.scope_id


@contextmanager
def enter_request_scope_context(**bindings: object) -> Generator[ScopeContext]:
    """Enter a request scope context seeded with bindings."""
    parent_binding = REQUEST_SCOPE_CONTEXT_VAR.get()
    parent = None if parent_binding is None else parent_binding.scope
    scope_context = ScopeContext(_parent=parent)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    token = REQUEST_SCOPE_CONTEXT_VAR.set(RequestScopeBinding(scope_context))
    request_id_token = _REQUEST_SCOPE_ID_VAR.set(object())
    try:
        yield scope_context
    finally:
        REQUEST_SCOPE_CONTEXT_VAR.reset(token)
        _REQUEST_SCOPE_ID_VAR.reset(request_id_token)
        scope_context.teardown.close()


@contextmanager
def bind_session_scope_binding(binding: SessionScopeBinding) -> Generator[ScopeContext]:
    """Bind a session scope binding to the current context."""
    token = SESSION_SCOPE_BINDING_VAR.set(binding)
    try:
        yield binding.scope
    finally:
        SESSION_SCOPE_BINDING_VAR.reset(token)

"""Active scope binding helpers.

Responsibility: manage request/session contextvars and scope activation lifecycles.
Usage: import when entering request scopes, binding sessions, or reading active scope ids.
Boundary: active binding orchestration only; no instance mutation or waiter logic.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
from contextlib import contextmanager
from typing import Iterator
from typing import Optional
from typing import cast

from di_effect_core.keys.core import NameKey
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.runtime.cleanup import dispose_scope_instances
from di_effect_core.scope.runtime.session import SessionScopeBinding

# ============================================================================
# Types and Constants
# ============================================================================

REQUEST_SCOPE_CONTEXT_VAR = cast(
    'contextvars.ContextVar[Optional[ScopeContext]]',
    contextvars.ContextVar(
        '_request_scope',
        default=None,
    ),
)
SESSION_SCOPE_BINDING_VAR = cast(
    'contextvars.ContextVar[Optional[SessionScopeBinding]]',
    contextvars.ContextVar(
        '_session_scope',
        default=None,
    ),
)
_REQUEST_SCOPE_ID_VAR = cast(
    'contextvars.ContextVar[Optional[object]]',
    contextvars.ContextVar(
        '_request_scope_id',
        default=None,
    ),
)

# ============================================================================
# Public API
# ============================================================================


def current_request_scope_id() -> Optional[object]:
    """Return the current request scope token, if any."""
    token = _REQUEST_SCOPE_ID_VAR.get()
    if token is None:
        return None
    return token


def current_session_scope_id() -> Optional[object]:
    """Return the current session scope token, if any."""
    binding = SESSION_SCOPE_BINDING_VAR.get()
    if binding is None:
        return None
    return binding.scope_id


@contextmanager
def enter_request_scope_context(**bindings: object) -> Iterator[ScopeContext]:
    """Enter a request scope context seeded with bindings."""
    parent = REQUEST_SCOPE_CONTEXT_VAR.get()
    scope_context = ScopeContext(_parent=parent)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    token = REQUEST_SCOPE_CONTEXT_VAR.set(scope_context)
    request_id_token = _REQUEST_SCOPE_ID_VAR.set(object())
    try:
        yield scope_context
    finally:
        current_scope = REQUEST_SCOPE_CONTEXT_VAR.get()
        REQUEST_SCOPE_CONTEXT_VAR.reset(token)
        _REQUEST_SCOPE_ID_VAR.reset(request_id_token)
        if current_scope is not None:
            dispose_scope_instances(current_scope)


@contextmanager
def bind_session_scope_binding(binding: SessionScopeBinding) -> Iterator[ScopeContext]:
    """Bind a session scope binding to the current context."""
    token = SESSION_SCOPE_BINDING_VAR.set(binding)
    try:
        yield binding.scope
    finally:
        SESSION_SCOPE_BINDING_VAR.reset(token)

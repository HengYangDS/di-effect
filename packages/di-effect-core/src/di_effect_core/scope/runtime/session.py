"""Session scope binding helpers.

Responsibility: build and hold mutable session bindings shared across contexts.
Usage: import when creating or storing session scope bindings.
Boundary: session binding construction only; no contextvar or cleanup logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Public API
# ============================================================================


@attrs.mutable
class SessionScopeBinding:
    """Mutable session binding shared across bound contexts."""

    scope: ScopeContext
    scope_id: object


def build_session_scope_binding(
    parent_binding: Optional[SessionScopeBinding],
    bindings: Mapping[str, object],
) -> SessionScopeBinding:
    """Build a new session binding with optional parent scope."""
    parent_scope = parent_binding.scope if parent_binding is not None else None
    scope_context = ScopeContext(_parent=parent_scope)

    for key, value in bindings.items():
        scope_context = scope_context.set(NameKey(key), value)

    return SessionScopeBinding(scope=scope_context, scope_id=object())

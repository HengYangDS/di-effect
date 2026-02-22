"""Scope helpers for injector composition.

Responsibility: Provide scope entry and cleanup helpers for injector contexts.
Usage: Used by Injector to enter scopes and perform shutdown cleanup.
Boundary: No registry or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_core.exceptions.contract import ContractError
from di_effect_core.injector.protocols import InjectorContext
from di_effect_core.injector.scopes import _scope_context
from di_effect_core.injector.scopes import _session_context
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Scopes',
]

# ============================================================================
# Types and Constants
# ============================================================================

_PRE_DESTROY_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


class Scopes:
    """Scope helpers bound to an injector context."""

    def __init__(self, ctx: InjectorContext) -> None:
        """Initialize scope helpers.

        Args:
            ctx: Injector context.
        """
        self._ctx = ctx

    def scope(self, **bindings: Any):
        """Enter a request scope context."""
        return _scope_context(
            self._ctx._hooks,
            self._ctx._version,
            self._ctx._graph_version,
            backend_info=self._ctx._map_backend_info,
            **bindings,
        )

    def session_scope(self, **bindings: Any):
        """Enter a session scope context."""
        return _session_context(
            self._ctx._hooks,
            self._ctx._version,
            self._ctx._graph_version,
            backend_info=self._ctx._map_backend_info,
            **bindings,
        )

    def tenant_scope(self, **bindings: Any):
        """Enter a tenant scope context (alias of session scope)."""
        return self.session_scope(**bindings)

    def clear_session(self) -> None:
        """Clear the current session scope instances."""
        ScopeManager.clear_session()

    def shutdown(self) -> None:
        """Invoke pre-destroy hooks on singleton instances.

        Raises:
            ContractError: If a pre_destroy hook fails.
        """
        for _, instance in self._ctx._scope.iter_singletons():
            if hasattr(instance, '__pre_destroy__'):
                try:
                    instance.__pre_destroy__()  # type: ignore[attr-defined]
                except _PRE_DESTROY_EXCEPTIONS as exc:
                    raise ContractError(f'pre_destroy failed: {exc}') from exc

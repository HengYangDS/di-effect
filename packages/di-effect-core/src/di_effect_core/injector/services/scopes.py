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
            ctx (InjectorContext): Injector context.
        """
        self._ctx = ctx

    def scope(self, **bindings: Any) -> Any:
        """Enter a request scope context.

        Args:
            **bindings (Any): Values bound into the request scope.

        Returns:
            Any: Request scope context manager.
        """
        return _scope_context(
            self._ctx._hooks,
            self._ctx._version,
            self._ctx._graph_version,
            backend_info=self._ctx._map_backend_info,
            **bindings,
        )

    def session_scope(self, **bindings: Any) -> Any:
        """Enter a session scope context.

        Args:
            **bindings (Any): Values bound into the session scope.

        Returns:
            Any: Session scope context manager.
        """
        return _session_context(
            self._ctx._hooks,
            self._ctx._version,
            self._ctx._graph_version,
            backend_info=self._ctx._map_backend_info,
            **bindings,
        )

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
                    instance.__pre_destroy__()
                except _PRE_DESTROY_EXCEPTIONS as exc:
                    raise ContractError(f'pre_destroy failed: {exc}') from exc

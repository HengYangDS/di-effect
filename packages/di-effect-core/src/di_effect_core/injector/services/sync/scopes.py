"""Scope helpers for injector composition.

Responsibility: Provide scope entry and cleanup helpers for injector contexts.
Usage: Used by Injector to enter scopes and perform shutdown cleanup.
Boundary: No registry or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

from attrs import frozen

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.injector.protocols import InjectorContext
from di_effect_core.injector.scopes import request_scope_context
from di_effect_core.injector.scopes import session_context
from di_effect_core.scope.manager import ScopeManager

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Types and Constants
# ============================================================================

_PRE_DESTROY_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


@frozen
class Scopes:
    """Scope helpers bound to an injector context."""

    _ctx: InjectorContext

    def scope(self, **bindings: object) -> object:
        """Enter a request scope context."""
        return request_scope_context(
            self._ctx._hooks,
            self._ctx._version,
            self._ctx._graph_version,
            backend_info=self._ctx._map_backend_info,
            **bindings,
        )

    def session_scope(self, **bindings: object) -> object:
        """Enter a session scope context."""
        return session_context(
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
        """Invoke pre-destroy hooks on singleton instances."""
        for _, instance in self._ctx._scope.iter_singletons():
            pre_destroy = getattr(instance, '__pre_destroy__', None)
            if callable(pre_destroy):
                pre_destroy_fn = cast('Callable[[], object]', pre_destroy)
                try:
                    pre_destroy_fn()
                except _PRE_DESTROY_EXCEPTIONS as exc:
                    raise ContractError(f'pre_destroy failed: {exc}') from exc

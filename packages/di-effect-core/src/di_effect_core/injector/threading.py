"""Thread-safe injector variant for multi-threaded use.

Responsibility: Provide thread-safe resolution by guarding scope caches.
Usage: Use in multi-threaded resolution contexts.
Boundary: Not for async-only workflows.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
from contextlib import contextmanager
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.injector.scopes import _scope_context_base
from di_effect_core.registry.registry import Registry
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ThreadSafeInjector',
]

# ============================================================================
# Public API
# ============================================================================


class ThreadSafeInjector(Injector):
    """Read path lock-free, scope writes locked."""

    # Initialization
    def __init__(
        self,
        config: Optional[DIConfig] = None,
        *,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
    ) -> None:
        """Initialize the thread-safe injector.

        Args:
            config: Optional injector configuration.
            registry: Optional registry override.
            graph: Optional dependency graph override.
            hooks: Optional hook manager override.
        """
        super().__init__(registry=registry, graph=graph, hooks=hooks, config=config)
        self._scope = ScopeManager(
            self._version,
            lock=threading.RLock(),
            max_singletons=self._config.limits.max_singletons,
            map_backend_factory=self._map_backend_factory,
        )

    def session_scope(self, **bindings):
        """Enter a session scope context shared across threads.

        Returns:
            Context manager yielding a SessionToken for explicit propagation.

        Notes:
            Use ``bind_session(token)`` inside worker threads to share the session.
        """

        @contextmanager
        def _enter_session(**scope_bindings):
            token = ScopeManager.new_session(**scope_bindings)
            with ScopeManager.bind_session(token):
                try:
                    yield token
                finally:
                    ScopeManager.close_session(token)

        return _scope_context_base(
            self._hooks,
            self._version,
            self._graph_version,
            scope_name='session',
            enter_scope=_enter_session,
            backend_info=self._map_backend_info,
            bindings=bindings,
        )

    def bind_session(self, token):
        """Bind a session token to the current thread context."""
        return ScopeManager.bind_session(token)

    def tenant_scope(self, **bindings):
        """Enter a tenant scope context (alias of session scope)."""
        return self.session_scope(**bindings)

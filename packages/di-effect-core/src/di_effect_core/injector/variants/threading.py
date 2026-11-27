"""Thread-safe injector variant for multi-threaded use.

Responsibility: Provide thread-safe resolution by guarding scope caches.
Usage: Use in multi-threaded resolution contexts.
Boundary: Not for async-only workflows.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
from collections.abc import Generator
from contextlib import AbstractContextManager
from contextlib import contextmanager
from typing import cast

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.scopes import scope_context_base
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.core import Registry
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.manager import SessionToken

# ============================================================================
# Public API
# ============================================================================


class ThreadSafeInjector(Injector):
    """Read path lock-free, scope writes locked."""

    # Initialization
    def __init__(
        self,
        config: DIConfig | None = None,
        *,
        registry: Registry | None = None,
        graph: DependencyGraph | None = None,
        hooks: HookManager | None = None,
    ) -> None:
        """Initialize the thread-safe injector."""
        super().__init__(registry=registry, graph=graph, hooks=hooks, config=config)
        self._scope = ScopeManager(
            self._version,
            registry=self._registry,
            lock=threading.RLock(),
            max_singletons=self._config.limits.max_singletons,
            map_backend_factory=self._map_backend_factory,
        )

    def session_scope(self, **bindings: object) -> AbstractContextManager[SessionToken]:
        """Enter a session scope context shared across threads.

        Notes:
            Use ``bind_session(token)`` inside worker threads to share the session.
        """

        @contextmanager
        def _enter_session(**scope_bindings: object) -> Generator[SessionToken]:
            token = ScopeManager.new_session(**scope_bindings)
            with ScopeManager.bind_session(token):
                try:
                    yield token
                finally:
                    ScopeManager.close_session(token)

        return cast(
            "AbstractContextManager[SessionToken]",
            self._scope.active_version(
                scope_context_base(
                    self._hooks,
                    self._version,
                    self._graph_version,
                    scope_name="session",
                    enter_scope=_enter_session,
                    backend_info=self._map_backend_info,
                    bindings=bindings,
                )
            ),
        )

    def bind_session(self, token: SessionToken) -> AbstractContextManager[object]:
        """Bind a session token to the current thread context."""
        return ScopeManager.bind_session(token)

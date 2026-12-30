"""DolphinDB self-managed session-reuse pool.

Responsibility: Provide self-managed session reuse over plain DolphinDB sessions.
Usage: Use when session reuse is needed without binding to DolphinDB's native pool surfaces.
Boundary: Pooled client helpers and DI wiring live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Generator
from contextlib import contextmanager

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.resolution import resolve_ddb_session_reuse_config
from di_effect_adapters.database.dolphindb.config.session_reuse import DdbSessionReuseConfig
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_adapters.database.resource_pool import ResourcePool

# ============================================================================
# Public API
# ============================================================================


class DolphinDbSessionReusePool:
    """Self-managed session reuse pool for DolphinDB."""

    def __init__(
        self,
        config: DdbSessionReuseConfig | DdbConnectionConfig | DdbEndpoint | str,
        user: str | None = None,
        password: str | None = None,
        *,
        session_factory: Callable[[], object] | None = None,
        module: object | None = None,
    ) -> None:
        """Initialize one self-managed DolphinDB session-reuse pool."""
        self._config = resolve_ddb_session_reuse_config(config, user=user, password=password)
        self._session_factory = session_factory
        self._module = module
        self._pool = ResourcePool(
            self._create_session,
            max_size=self._config.reuse.max_size,
            keepalive_s=self._config.reuse.keepalive_s,
        )

    @property
    def max_size(self) -> int:
        """Return the maximum reuse-pool size."""
        return self._config.reuse.max_size

    @property
    def keepalive_s(self) -> float:
        """Return the reuse keepalive interval in seconds."""
        return self._config.reuse.keepalive_s

    def _create_session(self) -> object:
        """Create session."""
        if self._session_factory is not None:
            return self._session_factory()
        return create_dolphindb_session(
            self._config.connection,
            module=self._module,
        )

    def acquire(self, *, timeout: float | None = None) -> object:
        """Acquire a DolphinDB session from the pool."""
        return self._pool.acquire(timeout=timeout)

    def release(self, session: object) -> None:
        """Release a DolphinDB session back to the pool."""
        self._pool.release(session)

    def close(self) -> None:
        """Close the session-reuse pool and release resources."""
        self._pool.close()

    @contextmanager
    def session_scope(self, *, timeout: float | None = None) -> Generator[object]:
        """Yield a DolphinDB session from the pool."""
        session = self._pool.acquire(timeout=timeout)
        try:
            yield session
        except BaseException:
            self._pool.discard(session)
            raise
        self._pool.release(session)

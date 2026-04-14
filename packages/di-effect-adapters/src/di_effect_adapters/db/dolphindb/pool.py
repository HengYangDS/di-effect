"""DolphinDB session pool helpers for di-effect.

Responsibility: Provide pooled DolphinDB sessions and clients.
Usage: Use to reuse DolphinDB sessions across calls.
Boundary: No DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_adapters.pool import ResourcePool
from di_effect_adapters.pool import normalize_keepalive
from di_effect_adapters.pool import normalize_pool_size
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_adapters.db.dolphindb.client import create_dolphindb_session
from di_effect_adapters.db.dolphindb.client import run_dolphindb_script

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DolphinDbPooledClient',
    'DolphinDbSessionPool',
]

# ============================================================================
# Public API
# ============================================================================


class DolphinDbSessionPool:
    """Simple session pool for DolphinDB."""

    def __init__(
        self,
        url: str,
        user: Optional[str] = None,
        password: Optional[str] = None,
        *,
        max_size: int = 5,
        keepalive_s: float = 0.0,
        session_factory: Optional[Callable[[], Any]] = None,
        module: Optional[object] = None,
    ) -> None:
        """Initialize a DolphinDB session pool.

        Args:
            url (str): DolphinDB server URL.
            user (Optional[str]): Optional username.
            password (Optional[str]): Optional password.
            max_size (int): Maximum pool size.
            keepalive_s (float): Optional keepalive interval in seconds.
            session_factory (Optional[Callable[[], Any]]): Optional custom session factory.
            module (Optional[object]): Optional DolphinDB module override.
        """
        self._url = normalize_non_empty_str(url, field='url')
        self._user = normalize_optional_str(user, field='user')
        self._password = normalize_optional_str(password, field='password')
        self._max_size = normalize_pool_size(max_size, field='max_size')
        self._keepalive_s = normalize_keepalive(keepalive_s, field='keepalive_s')
        self._session_factory = session_factory
        self._module = module
        self._pool = ResourcePool(
            self._create_session,
            max_size=self._max_size,
            keepalive_s=self._keepalive_s,
        )

    @property
    def max_size(self) -> int:
        """Return the maximum pool size.

        Returns:
            int: Computed result.
        """
        return self._max_size

    @property
    def keepalive_s(self) -> float:
        """Return the keepalive interval in seconds.

        Returns:
            float: Computed result.
        """
        return self._keepalive_s

    def _create_session(self) -> Any:
        """Create session.

        Returns:
            Any: Computed result.
        """
        if self._session_factory is not None:
            return self._session_factory()
        return create_dolphindb_session(
            self._url,
            user=self._user,
            password=self._password,
            module=self._module,
        )

    def acquire(self, *, timeout: Optional[float] = None) -> Any:
        """Acquire a DolphinDB session from the pool.

        Args:
            timeout (Optional[float]): Optional timeout in seconds.

        Returns:
            Any: DolphinDB session instance.
        """
        return self._pool.acquire(timeout=timeout)

    def release(self, session: Any) -> None:
        """Release a DolphinDB session back to the pool.

        Args:
            session (Any): DolphinDB session to release.
        """
        self._pool.release(session)

    def close(self) -> None:
        """Close the session pool and release resources."""
        self._pool.close()

    @contextmanager
    def session_scope(self, *, timeout: Optional[float] = None) -> Iterator[Any]:
        """Yield a DolphinDB session from the pool.

        Args:
            timeout (Optional[float]): Optional timeout in seconds.

        Yields:
            Any: DolphinDB session instance.
        """
        session = self._pool.acquire(timeout=timeout)
        try:
            yield session
        finally:
            self._pool.release(session)


@frozen
class DolphinDbPooledClient:
    """DolphinDB client backed by a session pool.

    Attributes:
        pool (DolphinDbSessionPool): Stored pool.
    """

    pool: DolphinDbSessionPool

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        """Run a DolphinDB script using a pooled session.

        Args:
            script_path (str): Path to the script file.
            params (Mapping[str, object]): Script parameter mapping.

        Returns:
            object: Script execution result.
        """
        with self.pool.session_scope() as session:
            return run_dolphindb_script(session, script_path, params)

"""DolphinDB configuration models for di-effect.

Responsibility: Provide normalized config containers for DolphinDB clients.
Usage: Use to validate connection and pool parameters.
Boundary: No connection/session management logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_db.sessions.pool import _normalize_keepalive
from di_effect_db.sessions.pool import _normalize_pool_size

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DdbConfig',
    'DdbPoolConfig',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbConfig:
    """DolphinDB connection configuration.

    Attributes:
        url (str): DolphinDB endpoint URL.
        user (Optional[str]): Optional user name for authentication.
        password (Optional[str]): Optional password for authentication.
    """

    url: str
    user: Optional[str] = None
    password: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize connection config fields."""
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(
            self,
            'password',
            normalize_optional_str(self.password, field='password'),
        )


@frozen
class DdbPoolConfig:
    """Configuration for a DolphinDB session pool.

    Attributes:
        url (str): DolphinDB endpoint URL.
        user (Optional[str]): Optional user name for authentication.
        password (Optional[str]): Optional password for authentication.
        pool_size (int): Maximum number of pooled sessions.
        keepalive_s (Optional[float]): Optional keepalive interval in seconds.
    """

    url: str
    user: Optional[str] = None
    password: Optional[str] = None
    pool_size: int = 5
    keepalive_s: Optional[float] = None

    def __attrs_post_init__(self) -> None:
        """Normalize pool config fields."""
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'user', normalize_optional_str(self.user, field='user'))
        object.__setattr__(
            self,
            'password',
            normalize_optional_str(self.password, field='password'),
        )
        object.__setattr__(
            self,
            'pool_size',
            _normalize_pool_size(self.pool_size, field='pool_size'),
        )
        object.__setattr__(
            self,
            'keepalive_s',
            _normalize_keepalive(self.keepalive_s, field='keepalive_s'),
        )

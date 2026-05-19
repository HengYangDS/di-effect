"""DolphinDB self-managed session-reuse profile.

Responsibility: Define the semantic configuration for self-managed DolphinDB session reuse.
Usage: Import when constructing or injecting DolphinDB session-reuse configuration.
Boundary: Profile composition and reuse sizing only; vendor-native pool semantics live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.resource_pool import normalize_keepalive
from di_effect_adapters.database.resource_pool import normalize_pool_size
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbSessionReuseOptions:
    """Resource-pool settings for DolphinDB session reuse."""

    max_size: int = 5
    keepalive_s: float = 0.0

    def __attrs_post_init__(self) -> None:
        """Normalize pool option fields."""
        object.__setattr__(
            self,
            'max_size',
            normalize_pool_size(self.max_size, field='max_size'),
        )
        object.__setattr__(
            self,
            'keepalive_s',
            normalize_keepalive(self.keepalive_s, field='keepalive_s'),
        )


@frozen
class DdbSessionReuseConfig:
    """Configuration for self-managed DolphinDB session reuse."""

    connection: DdbConnectionConfig = field()
    reuse: DdbSessionReuseOptions = field(factory=DdbSessionReuseOptions)

    def __attrs_post_init__(self) -> None:
        """Normalize connection input."""
        object.__setattr__(self, 'connection', _normalize_connection(self.connection))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_connection(value: object) -> DdbConnectionConfig:
    """Normalize one pooling connection input into a DolphinDB session config."""
    if isinstance(value, DdbConnectionConfig):
        return value
    if isinstance(value, DdbEndpoint):
        return DdbConnectionConfig(endpoint=value)
    if isinstance(value, str):
        return DdbConnectionConfig(endpoint=DdbEndpoint(value))
    message = 'connection must be a DdbConnectionConfig, DdbEndpoint, or non-empty address string'
    raise TypeError(message)

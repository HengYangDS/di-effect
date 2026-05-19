"""DolphinDB connection profile.

Responsibility: Compose endpoint, `Session(...)`, and `Session.connect(...)` surfaces into one profile.
Usage: Import when constructing or injecting DolphinDB connection configuration.
Boundary: Connection data composition only; no vendor-argument projection or runtime behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbConnectionConfig:
    """DolphinDB connection configuration."""

    endpoint: DdbEndpoint = field()
    session: DdbSessionOptions = field(factory=DdbSessionOptions)
    connect: DdbConnectOptions = field(factory=DdbConnectOptions)

    def __attrs_post_init__(self) -> None:
        """Normalize endpoint input."""
        object.__setattr__(self, 'endpoint', _normalize_endpoint(self.endpoint))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_endpoint(value: object) -> DdbEndpoint:
    """Normalize one endpoint input into a DolphinDB endpoint model."""
    if isinstance(value, DdbEndpoint):
        return value
    if isinstance(value, str):
        return DdbEndpoint(value)
    message = 'endpoint must be a DdbEndpoint or non-empty address string'
    raise TypeError(message)

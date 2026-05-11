"""Config resolution helpers for DolphinDB adapters.

Responsibility: Resolve public DolphinDB config inputs into concrete connection and session-reuse profiles.
Usage: Internal to DolphinDB adapter public surfaces that accept endpoint/profile shorthand.
Boundary: Input resolution only; no vendor kwargs projection or session creation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Union
from typing import cast

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.session_reuse import DdbSessionReuseConfig
from di_effect_compat.runtime.attrs import evolve

# ============================================================================
# Public API
# ============================================================================


def resolve_ddb_connection_config(
    config: Union[DdbConnectionConfig, DdbEndpoint, str],
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
) -> DdbConnectionConfig:
    """Resolve a public config input into a concrete session profile."""
    if isinstance(config, str):
        return DdbConnectionConfig(endpoint=DdbEndpoint(config, user=user, password=password))
    if isinstance(config, DdbEndpoint):
        return DdbConnectionConfig(
            endpoint=_with_credentials(config, user=user, password=password),
        )
    endpoint = _with_credentials(config.endpoint, user=user, password=password)
    if endpoint is config.endpoint:
        return config
    return cast(DdbConnectionConfig, evolve(config, endpoint=endpoint))


def resolve_ddb_session_reuse_config(
    config: Union[DdbSessionReuseConfig, DdbConnectionConfig, DdbEndpoint, str],
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
) -> DdbSessionReuseConfig:
    """Resolve a public session-reuse config input into a concrete reuse profile."""
    if isinstance(config, DdbSessionReuseConfig):
        connection = resolve_ddb_connection_config(config.connection, user=user, password=password)
        if connection is config.connection:
            return config
        return cast(DdbSessionReuseConfig, evolve(config, connection=connection))
    return DdbSessionReuseConfig(
        connection=resolve_ddb_connection_config(config, user=user, password=password)
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _with_credentials(
    endpoint: DdbEndpoint,
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
) -> DdbEndpoint:
    """Return a credential-adjusted endpoint when overrides are supplied."""
    if user is None and password is None:
        return endpoint
    updates: Dict[str, Optional[str]] = {}
    if user is not None:
        updates['user'] = user
    if password is not None:
        updates['password'] = password
    return cast(DdbEndpoint, evolve(endpoint, **updates))

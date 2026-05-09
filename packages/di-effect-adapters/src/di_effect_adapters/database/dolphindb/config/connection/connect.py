"""DolphinDB `Session.connect(...)` configuration surface.

Responsibility: Model connect-call options and project them onto vendor connect kwargs.
Usage: Import when building one DolphinDB connection profile or connecting one session.
Boundary: Connect-call data and projection only; no `Session(...)` behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig

# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbConnectOptions:
    """DolphinDB `Session.connect(...)` option group."""

    startup: Optional[str] = None
    high_availability: bool = False
    high_availability_sites: Optional[Tuple[str, ...]] = None
    keep_alive_time: Optional[int] = None
    reconnect: bool = False
    try_reconnect_nums: Optional[int] = None
    read_timeout: Optional[int] = None
    write_timeout: Optional[int] = None

    def __attrs_post_init__(self) -> None:
        """Normalize connect option fields."""
        object.__setattr__(
            self,
            'startup',
            normalize_optional_str(self.startup, field='startup'),
        )
        object.__setattr__(
            self,
            'high_availability',
            _normalize_bool(self.high_availability, field='high_availability'),
        )
        object.__setattr__(
            self,
            'high_availability_sites',
            _normalize_sites(
                self.high_availability_sites,
                field='high_availability_sites',
            ),
        )
        if self.high_availability_sites is not None:
            object.__setattr__(self, 'high_availability', True)
        object.__setattr__(
            self,
            'keep_alive_time',
            _normalize_optional_int(self.keep_alive_time, field='keep_alive_time'),
        )
        object.__setattr__(
            self,
            'reconnect',
            _normalize_bool(self.reconnect, field='reconnect'),
        )
        object.__setattr__(
            self,
            'try_reconnect_nums',
            _normalize_optional_int(
                self.try_reconnect_nums,
                field='try_reconnect_nums',
            ),
        )
        object.__setattr__(
            self,
            'read_timeout',
            _normalize_optional_int(self.read_timeout, field='read_timeout'),
        )
        object.__setattr__(
            self,
            'write_timeout',
            _normalize_optional_int(self.write_timeout, field='write_timeout'),
        )


def connect_argument_items(config: 'DdbConnectionConfig') -> Tuple[Tuple[str, object], ...]:
    """Return connect keyword arguments excluding endpoint identity fields."""
    connect_options = config.connect
    options: List[Tuple[str, object]] = []
    if connect_options.startup is not None:
        options.append(('startup', connect_options.startup))
    if connect_options.high_availability:
        options.append(('highAvailability', True))
    if connect_options.high_availability_sites is not None:
        options.append(('highAvailabilitySites', connect_options.high_availability_sites))
    if connect_options.keep_alive_time is not None:
        options.append(('keepAliveTime', connect_options.keep_alive_time))
    if connect_options.reconnect or (
        connect_options.try_reconnect_nums is not None and not connect_options.high_availability
    ):
        options.append(('reconnect', True))
    if connect_options.try_reconnect_nums is not None:
        options.append(('tryReconnectNums', connect_options.try_reconnect_nums))
    if connect_options.read_timeout is not None:
        options.append(('readTimeout', connect_options.read_timeout))
    if connect_options.write_timeout is not None:
        options.append(('writeTimeout', connect_options.write_timeout))
    return tuple(options)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_bool(value: bool, *, field: str) -> bool:
    """Normalize a required boolean field."""
    if type(value) is not bool:
        message = f'{field} must be a bool'
        raise TypeError(message)
    return value


def _normalize_optional_int(value: Optional[int], *, field: str) -> Optional[int]:
    """Normalize an optional non-negative integer field."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        message = f'{field} must be a non-negative integer'
        raise ValueError(message)
    return value


def _normalize_sites(
    value: Optional[Sequence[str]],
    *,
    field: str,
) -> Optional[Tuple[str, ...]]:
    """Normalize DolphinDB failover site definitions."""
    if value is None:
        return None
    if isinstance(value, str):
        return (normalize_non_empty_str(value, field=field),)
    normalized = []
    for item in value:
        normalized.append(normalize_non_empty_str(item, field=field))
    if not normalized:
        message = f'{field} must not be empty'
        raise ValueError(message)
    return tuple(normalized)

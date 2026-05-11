"""Redis cache source-handler construction.

Responsibility: Build Redis snapshot source handlers for cache connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.cache.redis.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_adapters.cache.redis import read_redis_snapshot
from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URL_KEY
from di_effect_data.io.runtime.handlers import SourceHandler

# ============================================================================
# Public API
# ============================================================================


def build_redis_snapshot_source_handler(
    *,
    client: Optional[object] = None,
    module: Optional[object] = None,
) -> SourceHandler:
    """Build one Redis snapshot source handler."""

    def _read(meta: Mapping[str, object]) -> object:
        params = resolve_params(meta, SOURCE_PARAMS_KEY)
        url_value = _coerce_optional_str(
            meta.get(SOURCE_URI_KEY) or meta.get(SOURCE_URL_KEY) or params.get('url')
        )
        host_value = _coerce_optional_str(params.get('host'))
        match_value = _coerce_optional_str(params.get('match'))
        include_types = _coerce_str_sequence(params.get('include_types'))
        return read_redis_snapshot(
            client=client,
            url=url_value,
            host=host_value,
            port=_coerce_optional_int(params.get('port')),
            db=_coerce_optional_int(params.get('db')),
            match=match_value,
            count=normalize_int(params.get('count'), default=1000),
            decode=bool(params.get('decode', True)),
            include_types=include_types,
            module=module,
        )

    return _read


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_optional_int(value: object) -> Optional[int]:
    """Coerce optional int."""
    if value is None:
        return None
    return normalize_int(value, default=0)


def _coerce_optional_str(value: object) -> Optional[str]:
    """Coerce optional str."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return str(value)


def _coerce_str_sequence(value: object) -> Optional[Sequence[str]]:
    """Coerce str sequence."""
    if value is None:
        return None
    if isinstance(value, str):
        return (value,)
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value)
    return None

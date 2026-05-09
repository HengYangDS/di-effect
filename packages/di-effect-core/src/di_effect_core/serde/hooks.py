"""Hook-aware serialization helpers.

Responsibility: Apply hook-based encoders before safe encoding so plugins can override.
Usage: Use when plugins should participate in serialization.
Boundary: Falls back to core safe encoding when no hooks apply.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Set

from di_effect_core.constants import DEFAULT_MAX_COLLECTION_SIZE
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.serde.core import SAFE_ENCODE_EXCEPTIONS
from di_effect_core.serde.core import SafeJSONEncoder
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Public API
# ============================================================================


def safe_encode_with_hooks(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> object:
    """Encode objects using hook overrides before safe encoding."""
    hooks = get_global_hooks()
    if not hooks.has_listeners():
        return safe_encode(obj, _seen=_seen, _max_collection_size=_max_collection_size)
    results = hooks.call_hook_collect('encode', obj=obj, obj_type=type(obj))
    for result in results:
        if result is not None:
            return result
    return safe_encode(obj, _seen=_seen, _max_collection_size=_max_collection_size)


class SafeJSONEncoderWithHooks(SafeJSONEncoder):
    """JSON encoder that applies hook-based encoders before safe encoding.

    Examples:
        >>> json.dumps(payload, cls=SafeJSONEncoderWithHooks)

    Notes:
        Use when plugins may add custom encoders for external types.
    """

    def default(self, o: object) -> object:
        """Encode objects using hooks before falling back to default."""
        try:
            return safe_encode_with_hooks(o)
        except SAFE_ENCODE_EXCEPTIONS:
            return super().default(o)

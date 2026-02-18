"""Hook-aware serialization helpers.

Responsibility: Apply hook-based encoders before safe encoding.
Usage: Use when plugins should participate in serialization.
Boundary: Falls back to core safe encoding when no hooks apply.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional
from typing import Set

from di_effect_core.constants import DEFAULT_MAX_COLLECTION_SIZE
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.serde.core import SafeJSONEncoder
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SafeJSONEncoderWithHooks',
    'safe_encode_with_hooks',
]

# ============================================================================
# Types and Constants
# ============================================================================

_SAFE_ENCODE_EXCEPTIONS = (AttributeError, OSError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def safe_encode_with_hooks(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> Any:
    """Safely encode objects, allowing hook-based overrides."""
    hooks = get_global_hooks()
    if not hooks.has_listeners():
        return safe_encode(obj, _seen=_seen, _max_collection_size=_max_collection_size)
    results = hooks.call_hook_collect('encode', obj=obj, obj_type=type(obj))
    for result in results:
        if result is not None:
            return result
    return safe_encode(obj, _seen=_seen, _max_collection_size=_max_collection_size)


class SafeJSONEncoderWithHooks(SafeJSONEncoder):
    """JSON encoder that applies hook-based encoders before safe_encode."""

    def default(self, o: Any) -> Any:
        try:
            return safe_encode_with_hooks(o)
        except _SAFE_ENCODE_EXCEPTIONS:
            return super().default(o)

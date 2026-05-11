"""Result logging helpers for safe payloads.

Responsibility: Provide log-safe encoding for Result values so call sites stay consistent.
Usage: Use when logging Result payloads.
Boundary: No logging backend selection.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Set
from typing import cast

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Public API
# ============================================================================


def to_log_dict(
    result: Result[object, object], redact_keys: Optional[Set[str]] = None
) -> Dict[str, object]:
    """Encode a Result into a log-safe dictionary.

    Notes:
        Values are encoded via safe_encode to ensure JSON-safe output.
    """
    keys = set(redact_keys or ())

    def _as_dict(meta: object) -> Dict[str, object]:
        to_dict = getattr(meta, 'to_dict', None)
        if callable(to_dict):
            payload = to_dict()
            if isinstance(payload, dict):
                return payload
        if isinstance(meta, Mapping):
            meta_mapping = cast(Mapping[object, object], meta)
            return {str(key): value for key, value in meta_mapping.items()}
        return {}

    def _redact(meta: Dict[str, object]) -> Dict[str, object]:
        if not keys:
            return {k: safe_encode(v) for k, v in meta.items()}
        return {k: '***' if k in keys else safe_encode(v) for k, v in meta.items()}

    if isinstance(result, Success):
        return {
            'success': True,
            'value': safe_encode(result.value),
            'tracing': _redact(_as_dict(result.tracing_context)),
            'audit': _redact(_as_dict(result.audit_metadata)),
        }
    if isinstance(result, Failure):
        return {
            'success': False,
            'error': safe_encode(result.error),
            'tracing': _redact(_as_dict(result.tracing_context)),
            'audit': _redact(_as_dict(result.audit_metadata)),
        }
    return {
        'success': False,
        'error': 'Invalid Result',
        'tracing': _redact(_as_dict(result.tracing_context)),
        'audit': _redact(_as_dict(result.audit_metadata)),
    }

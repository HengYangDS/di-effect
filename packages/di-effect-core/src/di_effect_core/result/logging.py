"""Safe encoding helpers for structured logs."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional
from typing import Set

from di_effect_core.result.core import Failure
from di_effect_core.result.core import Result
from di_effect_core.result.core import Success
from di_effect_core.serde import safe_encode

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'to_log_dict',
]

# ============================================================================
# Public API
# ============================================================================


def to_log_dict(result: Result[Any, Any], redact_keys: Optional[Set[str]] = None) -> Dict[str, Any]:
    keys = set(redact_keys or ())

    def _redact(meta: Dict[str, Any]) -> Dict[str, Any]:
        if not keys:
            return {k: safe_encode(v) for k, v in meta.items()}
        return {k: '***' if k in keys else safe_encode(v) for k, v in meta.items()}

    if isinstance(result, Success):
        return {
            'success': True,
            'value': safe_encode(result.value),
            'tracing': _redact(dict(result.tracing_context)),
            'audit': _redact(dict(result.audit_metadata)),
        }
    if isinstance(result, Failure):
        return {
            'success': False,
            'error': safe_encode(result.error),
            'tracing': _redact(dict(result.tracing_context)),
            'audit': _redact(dict(result.audit_metadata)),
        }
    return {
        'success': False,
        'error': 'Invalid Result',
        'tracing': _redact(dict(result.tracing_context)),
        'audit': _redact(dict(result.audit_metadata)),
    }

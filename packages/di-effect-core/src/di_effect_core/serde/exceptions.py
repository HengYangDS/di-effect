"""Exception serialization helpers for safe encoding.

Responsibility: Serialize exceptions into JSON-safe shapes so error payloads stay portable.
Usage: Use when encoding errors for logs or transport.
Boundary: No exception handling policy.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import traceback
from collections.abc import Mapping
from typing import Any
from typing import Protocol
from typing import cast

from typing_extensions import TypedDict
from typing_extensions import runtime_checkable

from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH

# ============================================================================
# Types and Constants
# ============================================================================

type _SerializedDict = dict[str, Any]

# ============================================================================
# Exceptions
# ============================================================================


@runtime_checkable
class StructuredException(Protocol):
    """Protocol for structured exceptions with context."""

    context: Mapping[str, Any]
    message: str
    code: str | int | None
    timestamp: datetime.datetime
    metadata: dict[str, Any]
    fingerprint: str


# ============================================================================
# Public API
# ============================================================================


class SerializedExceptionDict(TypedDict, total=False):
    """Typed dictionary for serialized exception data."""

    type: str
    message: str
    code: str | int
    context: dict[str, Any]
    cause: dict[str, Any]
    traceback: str
    timestamp: str


def serialize_exception(
    exc: Exception,
    recursive: bool = True,
    exclude_keys: set[str] | None = None,
    depth: int = 0,
    max_depth: int = DEFAULT_MAX_RECURSION_DEPTH,
    seen: set[int] | None = None,
    include_traceback: bool = False,
) -> SerializedExceptionDict:
    """Serialize an exception into a JSON-safe dictionary."""
    from di_effect_core.serde.core import safe_encode

    seen = seen or set()
    exc_id = id(exc)

    if exc_id in seen:
        return cast(
            SerializedExceptionDict,
            {
                'type': 'CycleDetected',
                'message': f'Cycle detected: {type(exc).__name__} at {hex(exc_id)}',
            },
        )
    seen.add(exc_id)

    exc_type = type(exc).__name__
    result: _SerializedDict = {
        'type': exc_type,
        'message': str(exc),
        'fingerprint': f'{exc_type}:',
    }

    if isinstance(exc, StructuredException):
        result.update(
            {
                'message': exc.message,
                'code': exc.code,
                'timestamp': exc.timestamp.isoformat(),
                'metadata': exc.metadata,
                'fingerprint': exc.fingerprint,
                'context': {
                    str(k): safe_encode(v, _seen=seen)
                    for k, v in exc.context.items()
                    if exclude_keys is None or k not in exclude_keys
                },
            }
        )
    elif hasattr(exc, 'context') and isinstance(exc.context, Mapping):
        context = exc.context
        result.update(
            {
                'message': getattr(exc, 'message', result['message']),
                'code': getattr(exc, 'code', None),
                'timestamp': getattr(
                    exc,
                    'timestamp',
                    datetime.datetime.now(datetime.UTC),
                ).isoformat(),
                'metadata': getattr(exc, 'metadata', {}),
                'fingerprint': getattr(exc, 'fingerprint', exc_type),
                'context': {
                    str(k): safe_encode(v, _seen=seen)
                    for k, v in context.items()
                    if exclude_keys is None or k not in exclude_keys
                },
            }
        )

    if include_traceback:
        tb = getattr(exc, '__traceback__', None)
        if tb:
            result['traceback'] = ''.join(traceback.format_exception(type(exc), exc, tb))

    if recursive:
        chain = _extract_exception_chain(
            exc,
            exclude_keys,
            depth,
            max_depth,
            seen,
            include_traceback,
        )
        if chain:
            result['cause'] = chain

    return cast(SerializedExceptionDict, result)


# ============================================================================
# Private Helpers
# ============================================================================


def _extract_exception_chain(
    exc: Exception,
    exclude_keys: set[str] | None,
    depth: int,
    max_depth: int,
    seen: set[int],
    include_traceback: bool,
) -> SerializedExceptionDict | None:
    """Extract exception chain (cause or context) recursively."""
    if depth >= max_depth:
        return None

    cause = getattr(exc, '__cause__', None) or getattr(exc, '__context__', None)
    if not cause or not isinstance(cause, Exception) or id(cause) in seen:
        return None

    return serialize_exception(
        cause,
        recursive=True,
        exclude_keys=exclude_keys,
        depth=depth + 1,
        max_depth=max_depth,
        seen=seen,
        include_traceback=include_traceback,
    )

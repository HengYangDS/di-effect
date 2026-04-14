"""Serialization helpers.

Responsibility: Normalize encoding and decoding with optional codecs.
Usage: Use to serialize payloads with preferred codec.
Boundary: No transport or schema management.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_ORJSON = optional('orjson')
_MSGPACK = optional('msgpack')
_MSGSPEC = optional('msgspec')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'json_dumps',
    'json_loads',
    'msgpack_dumps',
    'msgpack_loads',
    'msgspec_json_dumps',
    'msgspec_json_loads',
    'msgspec_msgpack_dumps',
    'msgspec_msgpack_loads',
]

# ============================================================================
# Public API
# ============================================================================


def json_dumps(value: Any) -> bytes:
    """Serialize to JSON bytes, preferring orjson when available.

    Args:
        value (Any): Input value.

    Returns:
        bytes: Computed result.
    """
    if optional_available(_ORJSON):
        orjson = _ORJSON.require('json_dumps')
        return cast(bytes, orjson.dumps(value))
    return json.dumps(value).encode(DEFAULT_ENCODING)


def json_loads(payload: Any) -> Any:
    """Deserialize JSON payload from bytes or string.

    Args:
        payload (Any): Input payload.

    Returns:
        Any: Computed result.
    """
    if optional_available(_ORJSON):
        orjson = _ORJSON.require('json_loads')
        return orjson.loads(payload)
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode(DEFAULT_ENCODING)
    return json.loads(payload)


def msgpack_dumps(value: Any) -> bytes:
    """Serialize using msgpack (requires msgpack).

    Args:
        value (Any): Input value.

    Returns:
        bytes: Computed result.
    """
    msgpack = _MSGPACK.require('msgpack_dumps')
    return cast(bytes, msgpack.packb(value, use_bin_type=True))


def msgpack_loads(payload: bytes) -> Any:
    """Deserialize msgpack payload (requires msgpack).

    Args:
        payload (bytes): Input payload.

    Returns:
        Any: Computed result.
    """
    msgpack = _MSGPACK.require('msgpack_loads')
    return msgpack.unpackb(payload, raw=False)


def msgspec_json_dumps(value: Any) -> bytes:
    """Serialize to JSON bytes using msgspec (requires msgspec).

    Args:
        value (Any): Input value.

    Returns:
        bytes: Computed result.
    """
    msgspec = _MSGSPEC.require('msgspec_json_dumps')
    return cast(bytes, msgspec.json.encode(value))


def msgspec_json_loads(payload: Any) -> Any:
    """Deserialize JSON payload using msgspec (requires msgspec).

    Args:
        payload (Any): Input payload.

    Returns:
        Any: Computed result.
    """
    msgspec = _MSGSPEC.require('msgspec_json_loads')
    return msgspec.json.decode(payload)


def msgspec_msgpack_dumps(value: Any) -> bytes:
    """Serialize using msgspec msgpack (requires msgspec).

    Args:
        value (Any): Input value.

    Returns:
        bytes: Computed result.
    """
    msgspec = _MSGSPEC.require('msgspec_msgpack_dumps')
    return cast(bytes, msgspec.msgpack.encode(value))


def msgspec_msgpack_loads(payload: bytes) -> Any:
    """Deserialize msgspec msgpack payload (requires msgspec).

    Args:
        payload (bytes): Input payload.

    Returns:
        Any: Computed result.
    """
    msgspec = _MSGSPEC.require('msgspec_msgpack_loads')
    return msgspec.msgpack.decode(payload)

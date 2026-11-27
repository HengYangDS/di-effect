"""Serialization helpers.

Responsibility: Normalize encoding and decoding with optional codecs.
Usage: Use to serialize payloads with preferred codec.
Boundary: No transport or schema management.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_MSGPACK
from di_effect_stdlib.registry import DEPENDENCY_MSGSPEC
from di_effect_stdlib.registry import DEPENDENCY_ORJSON

# ============================================================================
# Types and Constants
# ============================================================================

_ORJSON = stdlib_optional_dependency(DEPENDENCY_ORJSON)
_MSGPACK = stdlib_optional_dependency(DEPENDENCY_MSGPACK)
_MSGSPEC = stdlib_optional_dependency(DEPENDENCY_MSGSPEC)

# ============================================================================
# Public API
# ============================================================================


def json_dumps(value: object) -> bytes:
    """Serialize to JSON bytes, preferring orjson when available."""
    if optional_available(_ORJSON):
        orjson = _ORJSON.require("di_effect_stdlib.interop.serialization.json_dumps")
        return cast("bytes", orjson.dumps(value))
    return json.dumps(value).encode(DEFAULT_ENCODING)


def json_loads(payload: object) -> object:
    """Deserialize JSON payload from bytes or string."""
    if optional_available(_ORJSON):
        orjson = _ORJSON.require("di_effect_stdlib.interop.serialization.json_loads")
        return orjson.loads(payload)
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode(DEFAULT_ENCODING)
    if not isinstance(payload, str):
        raise TypeError("JSON payload must be str, bytes, or bytearray")
    return json.loads(payload)


def msgpack_dumps(value: object) -> bytes:
    """Serialize using msgpack (requires msgpack)."""
    msgpack = _MSGPACK.require("di_effect_stdlib.interop.serialization.msgpack_dumps")
    return cast("bytes", msgpack.packb(value, use_bin_type=True))


def msgpack_loads(payload: bytes) -> object:
    """Deserialize msgpack payload (requires msgpack)."""
    msgpack = _MSGPACK.require("di_effect_stdlib.interop.serialization.msgpack_loads")
    return msgpack.unpackb(payload, raw=False)


def msgspec_json_dumps(value: object) -> bytes:
    """Serialize to JSON bytes using msgspec (requires msgspec)."""
    msgspec = _MSGSPEC.require("di_effect_stdlib.interop.serialization.msgspec_json_dumps")
    return cast("bytes", msgspec.json.encode(value))


def msgspec_json_loads(payload: object) -> object:
    """Deserialize JSON payload using msgspec (requires msgspec)."""
    msgspec = _MSGSPEC.require("di_effect_stdlib.interop.serialization.msgspec_json_loads")
    return msgspec.json.decode(payload)


def msgspec_msgpack_dumps(value: object) -> bytes:
    """Serialize using msgspec msgpack (requires msgspec)."""
    msgspec = _MSGSPEC.require("di_effect_stdlib.interop.serialization.msgspec_msgpack_dumps")
    return cast("bytes", msgspec.msgpack.encode(value))


def msgspec_msgpack_loads(payload: bytes) -> object:
    """Deserialize msgspec msgpack payload (requires msgspec)."""
    msgspec = _MSGSPEC.require("di_effect_stdlib.interop.serialization.msgspec_msgpack_loads")
    return msgspec.msgpack.decode(payload)

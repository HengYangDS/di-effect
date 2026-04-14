"""JSON-safe serialization utilities for runtime values.

Responsibility: Convert objects to deterministic, JSON-encodable shapes so outputs are stable.
Usage: Use when producing JSON-safe payloads for logs or APIs.
Boundary: Hook-free; external types are optional adapters.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import decimal
import enum
import json
import pathlib
import threading
import uuid
from functools import singledispatch
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Type

from typing_extensions import Final
from typing_extensions import Protocol
from typing_extensions import TypeAlias
from typing_extensions import runtime_checkable

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.constants import DEFAULT_MAX_COLLECTION_SIZE
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.serde._external import _ACCESS_EXCEPTIONS
from di_effect_core.serde._external import _EXTERNAL_ENCODERS  # noqa: F401
from di_effect_core.serde._external import _EXTERNAL_LIB_TYPES  # noqa: F401
from di_effect_core.serde._external import _FALLBACK_EXCEPTIONS
from di_effect_core.serde._external import _encode_external
from di_effect_core.serde._external import _safe_getattr  # noqa: F401
from di_effect_core.serde._external import _try_encode_pandas  # noqa: F401
from di_effect_core.serde.exceptions import SerializedExceptionDict
from di_effect_core.serde.exceptions import serialize_exception

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SafeJSONEncoder',
    'safe_encode',
    'Shapeable',
]

# ============================================================================
# Types and Constants
# ============================================================================

EncoderFunc: TypeAlias = Callable[[Any], Any]
TypeEncoderMap: TypeAlias = Dict[Type[Any], EncoderFunc]

_SAFE_ENCODE_EXCEPTIONS = (
    AttributeError,
    KeyError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)
_SAFE_JSON_EXCEPTIONS = (AttributeError, OSError, RuntimeError, TypeError, ValueError)
_ENCODER_CALL_EXCEPTIONS = (TypeError, ValueError, AttributeError, KeyError)

# ============================================================================
# Protocols
# ============================================================================


@runtime_checkable
class Shapeable(Protocol):
    """Protocol for objects exposing a shape attribute.

    Attributes:
        shape (Any): Shape metadata exposed by array-like objects.

    Examples:
        >>> class Tensor:
        ...     shape = (2, 3)

    Notes:
        Enables lightweight detection of array-like objects without hard deps.
    """

    shape: Any


# ============================================================================
# Public API
# ============================================================================


def safe_encode(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> Any:
    """Encode objects into JSON-safe structures.

    Args:
        obj (Any): Object to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set (do not pass directly).
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Internal recursion depth counter (do not pass directly).

    Returns:
        Any: JSON-serializable representation of the object.

    Examples:
        >>> safe_encode({'key': 'value'})

    Notes:
        Favored for stable, portable payloads across logging and API boundaries.
        Recursion is capped at ``DEFAULT_MAX_RECURSION_DEPTH`` to prevent
        stack overflow on deeply nested or self-referential structures.
    """
    if _depth > DEFAULT_MAX_RECURSION_DEPTH:
        return '<MaxDepthExceeded: {0}>'.format(type(obj).__name__)
    try:
        obj_type = type(obj)
        encoder = _safe_encode_impl.dispatch(obj_type)
        return encoder(obj, _seen=_seen, _max_collection_size=_max_collection_size, _depth=_depth)
    except _SAFE_ENCODE_EXCEPTIONS:
        return _safe_fallback(obj)


class SafeJSONEncoder(json.JSONEncoder):
    """JSON encoder that applies safe encoding for complex objects.

    Examples:
        >>> json.dumps(payload, cls=SafeJSONEncoder)

    Notes:
        Ensures non-primitive values degrade to safe, deterministic shapes.
    """

    def default(self, o: Any) -> Any:
        """Use safe_encode for objects not handled by the base encoder.

        Args:
            o (Any): Object to encode.

        Returns:
            Any: JSON-serializable representation.
        """
        # noinspection PyBroadException
        try:
            return safe_encode(o)
        except _SAFE_JSON_EXCEPTIONS:
            return super().default(o)


# ============================================================================
# Private Helpers
# ============================================================================


@singledispatch
def _safe_encode_impl(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> Any:
    """Safely encode any object to a JSON-serializable format.

    Args:
        obj (Any): Object to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        Any: JSON-serializable representation of the object.
    """
    obj_type = type(obj)

    encoder = _get_encoder(obj_type)
    if encoder is not None:
        try:
            return encoder(obj)
        except _ENCODER_CALL_EXCEPTIONS:
            pass

    if hasattr(obj, '__attrs_attrs__'):
        try:
            return _encode_collection(
                attrs.asdict(obj, recurse=False),
                _seen or set(),
                _max_collection_size,
                _depth,
            )
        except _ACCESS_EXCEPTIONS:
            pass

    return _encode_external(obj, obj_type)


def _safe_fallback(obj: Any) -> Any:
    """Return a safe fallback representation.

    Args:
        obj (Any): Object that could not be safely encoded.

    Returns:
        Any: Fallback representation for the object.
    """
    try:
        return repr(obj)
    except _FALLBACK_EXCEPTIONS:
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except _FALLBACK_EXCEPTIONS:
            type_name = 'UnknownType'
        return '<Unrepresentable {0} at {1}>'.format(type_name, hex(obj_id))


@_safe_encode_impl.register(str)
@_safe_encode_impl.register(int)
@_safe_encode_impl.register(float)
@_safe_encode_impl.register(bool)
@_safe_encode_impl.register(type(None))
def _encode_primitive(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> Any:
    """Encode primitive values.

    Args:
        obj (Any): Primitive value to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        Any: Original primitive value.
    """
    return obj


@_safe_encode_impl.register(list)
@_safe_encode_impl.register(tuple)
@_safe_encode_impl.register(set)
@_safe_encode_impl.register(frozenset)
@_safe_encode_impl.register(dict)
def _encode_collection_type(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> Any:
    """Encode collection type.

    Args:
        obj (Any): Collection value to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        Any: JSON-safe encoded collection value.
    """
    seen = _seen or set()
    obj_id = id(obj)
    if obj_id in seen:
        return '<CycleDetected: {0} at {1}>'.format(type(obj).__name__, hex(obj_id))
    return _encode_collection(obj, seen, _max_collection_size, _depth)


@_safe_encode_impl.register(datetime.datetime)
@_safe_encode_impl.register(datetime.date)
@_safe_encode_impl.register(datetime.time)
def _encode_temporal(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> str:
    """Encode temporal values.

    Args:
        obj (Any): Temporal value to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        str: ISO-formatted temporal string.
    """
    return str(obj.isoformat())


@_safe_encode_impl.register(datetime.timedelta)
@_safe_encode_impl.register(pathlib.Path)
@_safe_encode_impl.register(pathlib.PurePath)
@_safe_encode_impl.register(uuid.UUID)
@_safe_encode_impl.register(decimal.Decimal)
def _encode_str_convertible(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> str:
    """Encode values convertible to string.

    Args:
        obj (Any): Value convertible to string.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        str: String representation of the value.
    """
    return str(obj)


@_safe_encode_impl.register(bytes)
def _encode_bytes(
    obj: bytes,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> str:
    """Encode bytes.

    Args:
        obj (bytes): Byte payload to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        str: Decoded text or hexadecimal representation.
    """
    try:
        return obj.decode(DEFAULT_ENCODING)
    except UnicodeDecodeError:
        return obj.hex()


@_safe_encode_impl.register(enum.Enum)
def _encode_enum(
    obj: enum.Enum,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> Any:
    """Encode enum.

    Args:
        obj (enum.Enum): Enum value to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        Any: JSON-safe representation of the enum value.
    """
    return safe_encode(
        obj.value, _seen=_seen, _max_collection_size=_max_collection_size, _depth=_depth + 1
    )


@_safe_encode_impl.register(Exception)
def _encode_exception(
    obj: Exception,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> SerializedExceptionDict:
    """Encode exception.

    Args:
        obj (Exception): Exception to encode.
        _seen (Optional[Set[int]]): Internal cycle-detection set.
        _max_collection_size (int): Maximum items to encode per collection.
        _depth (int): Current recursion depth.

    Returns:
        SerializedExceptionDict: Serialized exception payload.
    """
    return serialize_exception(obj, recursive=False, seen=_seen)


def _get_encoder(obj_type: Type[Any]) -> Optional[EncoderFunc]:
    """Resolve encoder for a type with caching and subclass matching.

    Args:
        obj_type (Type[Any]): Type whose encoder should be resolved.

    Returns:
        Optional[EncoderFunc]: Registered encoder for the type when available.
    """
    if obj_type in _RESOLVED_ENCODERS_CACHE:
        return _RESOLVED_ENCODERS_CACHE[obj_type]

    with _ENCODER_LOCK:
        if obj_type in _RESOLVED_ENCODERS_CACHE:
            return _RESOLVED_ENCODERS_CACHE[obj_type]

        for type_, encoder in _CUSTOM_ENCODERS.items():
            try:
                if issubclass(obj_type, type_):
                    _RESOLVED_ENCODERS_CACHE[obj_type] = encoder
                    return encoder
            except TypeError:
                pass

        _RESOLVED_ENCODERS_CACHE[obj_type] = None
        return None


def _encode_collection(obj: Any, seen: Set[int], max_size: int, depth: int = 0) -> Any:
    """Encode a collection with size limits, cycle detection, and depth guard.

    Args:
        obj (Any): Collection value to encode.
        seen (Set[int]): Object ids already visited during traversal.
        max_size (int): Maximum items to encode for a collection.
        depth (int): Current recursion depth.

    Returns:
        Any: JSON-safe encoded collection payload.
    """
    seen.add(id(obj))
    next_depth = depth + 1

    if isinstance(obj, (dict, Mapping)):
        res_dict = {}
        for i, (k, v) in enumerate(obj.items()):
            if i >= max_size:
                break
            res_dict[str(k)] = safe_encode(
                v, _seen=seen, _max_collection_size=max_size, _depth=next_depth
            )
        return res_dict

    res_list = []
    is_truncated = False
    for i, item in enumerate(obj):
        if i >= max_size:
            is_truncated = True
            break
        res_list.append(
            safe_encode(item, _seen=seen, _max_collection_size=max_size, _depth=next_depth)
        )

    if is_truncated:
        total: object
        try:
            total = len(obj)
        except _ACCESS_EXCEPTIONS:
            total = 'unknown'
        res_list.append('... (truncated, {0} items total)'.format(total))

    return res_list


# ============================================================================
# Module State
# ============================================================================

# Custom type encoders registry (thread-safe mutable state)
_CUSTOM_ENCODERS: Final[TypeEncoderMap] = {}

# Resolved encoder cache for performance (thread-safe mutable state)
_RESOLVED_ENCODERS_CACHE: Final[Dict[Type[Any], Optional[EncoderFunc]]] = {}

# Thread-safety lock for registry and cache
_ENCODER_LOCK: Final = threading.RLock()

safe_encode.register = _safe_encode_impl.register  # type: ignore[attr-defined]
safe_encode.dispatch = _safe_encode_impl.dispatch  # type: ignore[attr-defined]
safe_encode.registry = _safe_encode_impl.registry  # type: ignore[attr-defined]

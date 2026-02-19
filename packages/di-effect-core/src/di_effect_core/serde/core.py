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
import functools
import json
import pathlib
import sys
import threading
import uuid
from functools import singledispatch
from typing import Any
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Type
from typing import cast

from typing_extensions import Final
from typing_extensions import Protocol
from typing_extensions import TypeAlias
from typing_extensions import runtime_checkable

from di_effect_compat import attrs
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.constants import DEFAULT_MAX_COLLECTION_SIZE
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
ExternalLibCache: TypeAlias = Dict[str, Dict[str, Any]]

# NumPy scalar type names (lazy resolution)
_NUMPY_SCALAR_TYPES: Final[FrozenSet[str]] = frozenset(
    ['integer', 'floating', 'bool_', 'complexfloating']
)

# Pandas type configurations
_PANDAS_TYPE_CONFIGS: Final[tuple] = (
    ('DataFrame', 'pd.DataFrame'),
    ('Series', 'pd.Series'),
)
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
_ACCESS_EXCEPTIONS = (AttributeError, TypeError)
_FALLBACK_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_EXTERNAL_ENCODE_EXCEPTIONS = (TypeError, ValueError, AttributeError)

# ============================================================================
# Protocols
# ============================================================================


@runtime_checkable
class Shapeable(Protocol):
    """Protocol for objects exposing a shape attribute.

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
) -> Any:
    """Encode objects into JSON-safe structures.

    Args:
        obj: Object to encode.
        _seen: Internal cycle-detection set (do not pass directly).
        _max_collection_size: Maximum items to encode per collection.
    Returns:
        JSON-serializable representation of the object.
    Examples:
        >>> safe_encode({'key': 'value'})
    Notes:
        Favored for stable, portable payloads across logging and API boundaries.
    """
    try:
        obj_type = type(obj)
        encoder = _safe_encode_impl.dispatch(obj_type)
        return encoder(obj, _seen=_seen, _max_collection_size=_max_collection_size)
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
            o: Object to encode.
        Returns:
            JSON-serializable representation.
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
) -> Any:
    """Safely encode any object to a JSON-serializable format."""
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
            )
        except _ACCESS_EXCEPTIONS:
            pass

    return _encode_external(obj, obj_type)


def _safe_fallback(obj: Any) -> Any:
    """Internal helper for safe fallback."""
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
) -> Any:
    """Encode primitive values."""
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
) -> Any:
    """Encode collection type."""
    seen = _seen or set()
    obj_id = id(obj)
    if obj_id in seen:
        return '<CycleDetected: {0} at {1}>'.format(type(obj).__name__, hex(obj_id))
    return _encode_collection(obj, seen, _max_collection_size)


@_safe_encode_impl.register(datetime.datetime)
@_safe_encode_impl.register(datetime.date)
@_safe_encode_impl.register(datetime.time)
def _encode_temporal(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> str:
    """Encode temporal values."""
    return obj.isoformat()


@_safe_encode_impl.register(datetime.timedelta)
@_safe_encode_impl.register(pathlib.Path)
@_safe_encode_impl.register(pathlib.PurePath)
@_safe_encode_impl.register(uuid.UUID)
@_safe_encode_impl.register(decimal.Decimal)
def _encode_str_convertible(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> str:
    """Encode values convertible to string."""
    return str(obj)


@_safe_encode_impl.register(bytes)
def _encode_bytes(
    obj: bytes,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> str:
    """Encode bytes."""
    try:
        return obj.decode(DEFAULT_ENCODING)
    except UnicodeDecodeError:
        return obj.hex()


@_safe_encode_impl.register(enum.Enum)
def _encode_enum(
    obj: enum.Enum,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> Any:
    """Encode enum."""
    return safe_encode(obj.value, _seen=_seen, _max_collection_size=_max_collection_size)


@_safe_encode_impl.register(Exception)
def _encode_exception(
    obj: Exception,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> SerializedExceptionDict:
    """Encode exception."""
    return serialize_exception(obj, recursive=False, seen=_seen)


def _safe_getattr(obj: Any, name: str, fallback: Any = None) -> Any:
    """Internal helper for safe getattr."""
    try:
        return getattr(obj, name, fallback)
    except _ACCESS_EXCEPTIONS:
        return fallback


def _get_encoder(obj_type: Type[Any]) -> Optional[EncoderFunc]:
    """Resolve encoder for a type with caching and subclass matching."""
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


def _get_external_lib_type(
    lib_name: str,
    type_name: str,
    lib: Any,
) -> Optional[Type[Any]]:
    """Get and cache a type from an external library."""
    cache = _EXTERNAL_LIB_TYPES[lib_name]
    if type_name not in cache:
        cache[type_name] = _safe_getattr(lib, type_name)
    return cast(Optional[Type[Any]], cache[type_name])


def _encode_collection(obj: Any, seen: Set[int], max_size: int) -> Any:
    """Encode a collection with size limits and cycle detection."""
    seen.add(id(obj))

    if isinstance(obj, (dict, Mapping)):
        res_dict = {}
        for i, (k, v) in enumerate(obj.items()):
            if i >= max_size:
                break
            res_dict[str(k)] = safe_encode(v, _seen=seen, _max_collection_size=max_size)
        return res_dict

    res_list = []
    is_truncated = False
    for i, item in enumerate(obj):
        if i >= max_size:
            is_truncated = True
            break
        res_list.append(safe_encode(item, _seen=seen, _max_collection_size=max_size))

    if is_truncated:
        total: object
        try:
            total = len(obj)
        except _ACCESS_EXCEPTIONS:
            total = 'unknown'
        res_list.append('... (truncated, {0} items total)'.format(total))

    return res_list


def _try_encode_numpy(obj: Any, np: Any) -> Any:
    """Try to encode NumPy objects."""
    ndarray_t = _get_external_lib_type('numpy', 'ndarray', np)
    if ndarray_t and isinstance(obj, ndarray_t):
        shape = _safe_getattr(obj, 'shape', 'unknown')
        dtype = _safe_getattr(obj, 'dtype', 'unknown')
        return 'np.ndarray(shape={0}, dtype={1})'.format(shape, dtype)

    cache = _EXTERNAL_LIB_TYPES['numpy']
    if '_scalars' not in cache:
        cache['_scalars'] = tuple(
            filter(
                None,
                (_get_external_lib_type('numpy', tn, np) for tn in _NUMPY_SCALAR_TYPES),
            )
        )

    scalars = cache['_scalars']
    if scalars and isinstance(obj, scalars):
        try:
            return obj.item()
        except _EXTERNAL_ENCODE_EXCEPTIONS:
            pass

    return obj


def _try_encode_pandas(obj: Any, pd: Any) -> Any:
    """Try to encode Pandas objects."""
    for type_name, prefix in _PANDAS_TYPE_CONFIGS:
        t = _get_external_lib_type('pandas', type_name, pd)
        if t and isinstance(obj, t):
            shape = _safe_getattr(obj, 'shape', 'unknown')
            if type_name == 'Series':
                name = _safe_getattr(obj, 'name')
                return 'pd.Series(name={0}, shape={1})'.format(name, shape)
            return '{0}(shape={1})'.format(prefix, shape)

    ts_t = _get_external_lib_type('pandas', 'Timestamp', pd)
    if ts_t and isinstance(obj, ts_t):
        isoformat = getattr(obj, 'isoformat', None)
        if isoformat is None:
            return str(obj)
        return isoformat()

    p_t = _get_external_lib_type('pandas', 'Period', pd)
    if p_t and isinstance(obj, p_t):
        return str(obj)

    return obj


def _try_encode_xarray(obj: Any, xr: Any) -> Any:
    """Try to encode xarray objects."""
    da_t = _get_external_lib_type('xarray', 'DataArray', xr)
    if da_t and isinstance(obj, da_t):
        name = _safe_getattr(obj, 'name', 'unknown')
        dims = _safe_getattr(obj, 'dims', 'unknown')
        shape = _safe_getattr(obj, 'shape', 'unknown')
        return 'xr.DataArray(name={0}, dims={1}, shape={2})'.format(
            name,
            dims,
            shape,
        )

    ds_t = _get_external_lib_type('xarray', 'Dataset', xr)
    if ds_t and isinstance(obj, ds_t):
        dims = dict(_safe_getattr(obj, 'dims', {}))
        return 'xr.Dataset(dims={0})'.format(dims)

    return obj


def _encode_external(obj: Any, obj_type: Optional[Type[Any]] = None) -> Any:
    """Attempt to encode an object from external libraries with caching."""
    target_type = obj_type or type(obj)

    loaded_modules = sys.modules
    for lib_name in _EXTERNAL_ENCODERS:
        if lib_name in loaded_modules:
            encoder_func = _EXTERNAL_ENCODERS[lib_name]
            lib = loaded_modules[lib_name]
            try:
                res = encoder_func(obj, lib)
                if res is not obj:
                    with _ENCODER_LOCK:
                        _RESOLVED_ENCODERS_CACHE[target_type] = functools.partial(
                            encoder_func,
                            lib=lib,
                        )
                    return res
            except _EXTERNAL_ENCODE_EXCEPTIONS:
                pass

    if isinstance(obj, Shapeable):
        try:
            shape = obj.shape
            type_name = type(obj).__name__
            return '{0}(shape={1})'.format(type_name, shape)
        except _EXTERNAL_ENCODE_EXCEPTIONS:
            pass

    try:
        return repr(obj)
    except _FALLBACK_EXCEPTIONS:
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except _ACCESS_EXCEPTIONS:
            type_name = 'UnknownType'
        return '<Unrepresentable {0} at {1}>'.format(type_name, hex(obj_id))


# ============================================================================
# Module State
# ============================================================================

# Custom type encoders registry (thread-safe mutable state)
_CUSTOM_ENCODERS: Final[TypeEncoderMap] = {}

# Resolved encoder cache for performance (thread-safe mutable state)
_RESOLVED_ENCODERS_CACHE: Final[Dict[Type[Any], Optional[EncoderFunc]]] = {}

# Thread-safety lock for registry and cache
_ENCODER_LOCK: Final = threading.RLock()

# External library types cache (lazy-loaded for performance)
_EXTERNAL_LIB_TYPES: Final[ExternalLibCache] = {
    'numpy': {},
    'pandas': {},
    'xarray': {},
}

# External library encoder registry (Dict for O(1) lookup - hot path optimization)
_EXTERNAL_ENCODERS: Final[Dict[str, Callable[[Any, Any], Any]]] = {
    'numpy': _try_encode_numpy,
    'pandas': _try_encode_pandas,
    'xarray': _try_encode_xarray,
}

safe_encode.register = _safe_encode_impl.register  # type: ignore[attr-defined]
safe_encode.dispatch = _safe_encode_impl.dispatch  # type: ignore[attr-defined]
safe_encode.registry = _safe_encode_impl.registry  # type: ignore[attr-defined]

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
import sys
import threading
import uuid
from functools import singledispatch
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Sized
from typing import Tuple
from typing import cast

from typing_extensions import Final
from typing_extensions import Protocol
from typing_extensions import TypeAlias
from typing_extensions import runtime_checkable

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.constants import DEFAULT_MAX_COLLECTION_SIZE
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.serde.exceptions import SerializedExceptionDict
from di_effect_core.serde.exceptions import serialize_exception

# ============================================================================
# Types and Constants
# ============================================================================

_EncoderFunc: TypeAlias = Callable[[object], object]
_TypeEncoderMap: TypeAlias = Dict[type, _EncoderFunc]
SAFE_ENCODE_EXCEPTIONS = (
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
_NUMPY_SCALAR_TYPES: Final[FrozenSet[str]] = frozenset(
    ['integer', 'floating', 'bool_', 'complexfloating']
)
_PANDAS_TYPE_CONFIGS: Final[tuple] = (
    ('DataFrame', 'pd.DataFrame'),
    ('Series', 'pd.Series'),
)

# ============================================================================
# Protocols
# ============================================================================


@runtime_checkable
class Shapeable(Protocol):
    """Protocol for objects exposing a shape attribute."""

    shape: object


# ============================================================================
# Public API
# ============================================================================


def safe_encode(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> object:
    """Encode objects into JSON-safe structures."""
    if _depth > DEFAULT_MAX_RECURSION_DEPTH:
        return f'<MaxDepthExceeded: {type(obj).__name__}>'
    try:
        obj_type = type(obj)
        encoder = _safe_encode_dispatcher.dispatch(obj_type)
        return encoder(obj, _seen=_seen, _max_collection_size=_max_collection_size, _depth=_depth)
    except SAFE_ENCODE_EXCEPTIONS:
        return _safe_fallback(obj)


class SafeJSONEncoder(json.JSONEncoder):
    """JSON encoder that applies safe encoding for complex objects.

    Examples:
        >>> json.dumps(payload, cls=SafeJSONEncoder)

    Notes:
        Ensures non-primitive values degrade to safe, deterministic shapes.
    """

    def default(self, o: object) -> object:
        """Use safe_encode for objects not handled by the base encoder."""
        # noinspection PyBroadException
        try:
            return safe_encode(o)
        except _SAFE_JSON_EXCEPTIONS:
            return super().default(o)


# ============================================================================
# Private Helpers
# ============================================================================


class _IsoFormattable(Protocol):
    """Protocol for temporal values exposing isoformat."""

    def isoformat(self) -> str:
        """Return an ISO formatted value."""
        ...


@singledispatch
def _safe_encode_dispatcher(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> object:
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
                _depth,
            )
        except _ACCESS_EXCEPTIONS:
            pass

    return _encode_external(obj, obj_type)


def _safe_fallback(obj: object) -> object:
    """Return a safe fallback representation."""
    try:
        return repr(obj)
    except _FALLBACK_EXCEPTIONS:
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except _FALLBACK_EXCEPTIONS:
            type_name = 'UnknownType'
        return f'<Unrepresentable {type_name} at {hex(obj_id)}>'


@_safe_encode_dispatcher.register(str)
@_safe_encode_dispatcher.register(int)
@_safe_encode_dispatcher.register(float)
@_safe_encode_dispatcher.register(bool)
@_safe_encode_dispatcher.register(type(None))
def _encode_primitive(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> object:
    """Encode primitive values."""
    return obj


@_safe_encode_dispatcher.register(list)
@_safe_encode_dispatcher.register(tuple)
@_safe_encode_dispatcher.register(set)
@_safe_encode_dispatcher.register(frozenset)
@_safe_encode_dispatcher.register(dict)
def _encode_collection_type(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> object:
    """Encode collection type."""
    seen = _seen or set()
    obj_id = id(obj)
    if obj_id in seen:
        return f'<CycleDetected: {type(obj).__name__} at {hex(obj_id)}>'
    return _encode_collection(obj, seen, _max_collection_size, _depth)


@_safe_encode_dispatcher.register(datetime.datetime)
@_safe_encode_dispatcher.register(datetime.date)
@_safe_encode_dispatcher.register(datetime.time)
def _encode_temporal(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> str:
    """Encode temporal values."""
    return str(cast(_IsoFormattable, obj).isoformat())


@_safe_encode_dispatcher.register(datetime.timedelta)
@_safe_encode_dispatcher.register(pathlib.Path)
@_safe_encode_dispatcher.register(pathlib.PurePath)
@_safe_encode_dispatcher.register(uuid.UUID)
@_safe_encode_dispatcher.register(decimal.Decimal)
def _encode_str_convertible(
    obj: object,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> str:
    """Encode values convertible to string."""
    return str(obj)


@_safe_encode_dispatcher.register(bytes)
def _encode_bytes(
    obj: bytes,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> str:
    """Encode bytes."""
    try:
        return obj.decode(DEFAULT_ENCODING)
    except UnicodeDecodeError:
        return obj.hex()


@_safe_encode_dispatcher.register(enum.Enum)
def _encode_enum(
    obj: enum.Enum,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> object:
    """Encode enum."""
    return safe_encode(
        obj.value, _seen=_seen, _max_collection_size=_max_collection_size, _depth=_depth + 1
    )


@_safe_encode_dispatcher.register(Exception)
def _encode_exception(
    obj: Exception,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
    _depth: int = 0,
) -> SerializedExceptionDict:
    """Encode exception."""
    return serialize_exception(obj, recursive=False, seen=_seen)


def _get_encoder(obj_type: type) -> Optional[_EncoderFunc]:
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


def _encode_collection(obj: object, seen: Set[int], max_size: int, depth: int = 0) -> object:
    """Encode a collection with size limits, cycle detection, and depth guard."""
    seen.add(id(obj))
    next_depth = depth + 1

    if isinstance(obj, Mapping):
        mapping = cast(Mapping[object, object], obj)
        res_dict = {}
        for i, (k, v) in enumerate(mapping.items()):
            if i >= max_size:
                break
            res_dict[str(k)] = safe_encode(
                v, _seen=seen, _max_collection_size=max_size, _depth=next_depth
            )
        return res_dict

    res_list = []
    is_truncated = False
    for i, item in enumerate(cast(Iterable[object], obj)):
        if i >= max_size:
            is_truncated = True
            break
        res_list.append(
            safe_encode(item, _seen=seen, _max_collection_size=max_size, _depth=next_depth)
        )

    if is_truncated:
        total: object
        try:
            total = len(cast(Sized, obj))
        except _ACCESS_EXCEPTIONS:
            total = 'unknown'
        res_list.append(f'... (truncated, {total} items total)')

    return res_list


def _safe_getattr(obj: object, name: str, fallback: object = None) -> object:
    """Return ``getattr`` while treating attribute access failures as missing values."""
    try:
        return getattr(obj, name, fallback)
    except _ACCESS_EXCEPTIONS:
        return fallback


def _safe_mapping_attr(obj: object, name: str) -> Mapping[object, object]:
    """Return one mapping attribute or an empty mapping."""
    value = _safe_getattr(obj, name, {})
    if isinstance(value, Mapping):
        return cast(Mapping[object, object], value)
    return {}


def _get_external_lib_type(
    lib_name: str,
    type_name: str,
    lib: object,
) -> Optional[type]:
    """Get and cache a type from an optional external library."""
    cache = _EXTERNAL_LIB_TYPES[lib_name]
    if type_name not in cache:
        cache[type_name] = _safe_getattr(lib, type_name)
    value = cache[type_name]
    if isinstance(value, type):
        return value
    return None


def _try_encode_numpy(obj: object, np: object) -> object:
    """Try to encode NumPy objects."""
    ndarray_t = _get_external_lib_type('numpy', 'ndarray', np)
    if ndarray_t and isinstance(obj, ndarray_t):
        shape = _safe_getattr(obj, 'shape', 'unknown')
        dtype = _safe_getattr(obj, 'dtype', 'unknown')
        return f'np.ndarray(shape={shape}, dtype={dtype})'

    cache = _EXTERNAL_LIB_TYPES['numpy']
    if '_scalars' not in cache:
        cache['_scalars'] = tuple(
            filter(
                None,
                (_get_external_lib_type('numpy', tn, np) for tn in _NUMPY_SCALAR_TYPES),
            )
        )

    scalars = cast(Tuple[type, ...], cache['_scalars'])
    if scalars and isinstance(obj, scalars):
        try:
            return cast(DynamicValue, obj).item()
        except _EXTERNAL_ENCODE_EXCEPTIONS:
            pass

    return obj


def _try_encode_pandas(obj: object, pd: object) -> object:
    """Try to encode Pandas objects."""
    for type_name, prefix in _PANDAS_TYPE_CONFIGS:
        resolved_type = _get_external_lib_type('pandas', type_name, pd)
        if resolved_type and isinstance(obj, resolved_type):
            shape = _safe_getattr(obj, 'shape', 'unknown')
            if type_name == 'Series':
                name = _safe_getattr(obj, 'name')
                return f'pd.Series(name={name}, shape={shape})'
            return f'{prefix}(shape={shape})'

    ts_t = _get_external_lib_type('pandas', 'Timestamp', pd)
    if ts_t and isinstance(obj, ts_t):
        isoformat = getattr(obj, 'isoformat', None)
        if isoformat is None:
            return str(obj)
        return isoformat()

    period_t = _get_external_lib_type('pandas', 'Period', pd)
    if period_t and isinstance(obj, period_t):
        return str(obj)

    return obj


def _try_encode_xarray(obj: object, xr: object) -> object:
    """Try to encode xarray objects."""
    data_array_t = _get_external_lib_type('xarray', 'DataArray', xr)
    if data_array_t and isinstance(obj, data_array_t):
        name = _safe_getattr(obj, 'name', 'unknown')
        dims = _safe_getattr(obj, 'dims', 'unknown')
        shape = _safe_getattr(obj, 'shape', 'unknown')
        return f'xr.DataArray(name={name}, dims={dims}, shape={shape})'

    dataset_t = _get_external_lib_type('xarray', 'Dataset', xr)
    if dataset_t and isinstance(obj, dataset_t):
        dims = dict(_safe_mapping_attr(obj, 'dims'))
        return f'xr.Dataset(dims={dims})'

    return obj


def _load_serde_core() -> Optional[DynamicValue]:
    """Return the loaded serde core module."""
    module = sys.modules.get(__name__)
    if module is None:
        return None
    return cast(DynamicValue, module)


def _cache_resolved_encoder(
    serde_core: Optional[DynamicValue],
    target_type: type,
    encoder_func: Callable[[object, object], object],
    lib: object,
) -> None:
    """Cache a resolved external encoder in serde core."""
    if serde_core is None:
        return
    try:
        lock = serde_core._ENCODER_LOCK
        cache = serde_core._RESOLVED_ENCODERS_CACHE
    except AttributeError:
        return
    with lock:
        cache[target_type] = _bind_external_encoder(encoder_func, lib)


def _bind_external_encoder(
    encoder_func: Callable[[object, object], object],
    lib: object,
) -> _EncoderFunc:
    """Bind one external library handle to a unary encoder."""

    def encode(value: object) -> object:
        return encoder_func(value, lib)

    return encode


def _encode_shapeable(obj: object) -> Optional[str]:
    """Encode objects that expose a shape attribute."""
    if not isinstance(obj, Shapeable):
        return None
    try:
        shape = obj.shape
        type_name = type(obj).__name__
        return f'{type_name}(shape={shape})'
    except _EXTERNAL_ENCODE_EXCEPTIONS:
        return None


def _encode_external_libs(
    obj: object,
    target_type: type,
    serde_core: Optional[DynamicValue],
) -> Optional[object]:
    """Try external library encoders."""
    loaded_modules = sys.modules
    for lib_name, encoder_func in _EXTERNAL_ENCODERS.items():
        if lib_name not in loaded_modules:
            continue
        lib = loaded_modules[lib_name]
        try:
            res = encoder_func(obj, lib)
            if res is not obj:
                _cache_resolved_encoder(serde_core, target_type, encoder_func, lib)
                return res
        except _EXTERNAL_ENCODE_EXCEPTIONS:
            continue
    return None


def _fallback_repr(obj: object) -> object:
    """Return a safe repr fallback for unencodable objects."""
    try:
        return repr(obj)
    except _FALLBACK_EXCEPTIONS:
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except _ACCESS_EXCEPTIONS:
            type_name = 'UnknownType'
        return f'<Unrepresentable {type_name} at {hex(obj_id)}>'


def _encode_external(obj: object, obj_type: Optional[type] = None) -> object:
    """Attempt to encode an object from optional external libraries with caching."""
    target_type = obj_type or type(obj)
    serde_core = _load_serde_core()

    encoded = _encode_external_libs(obj, target_type, serde_core)
    if encoded is not None:
        return encoded

    shape_encoded = _encode_shapeable(obj)
    if shape_encoded is not None:
        return shape_encoded

    return _fallback_repr(obj)


# ============================================================================
# Module State
# ============================================================================

# External library types cache (lazy-loaded for performance)
_EXTERNAL_LIB_TYPES: Final[Dict[str, Dict[str, object]]] = {
    'numpy': {},
    'pandas': {},
    'xarray': {},
}
# External library encoder registry (Dict for O(1) lookup in the hot path)
_EXTERNAL_ENCODERS: Final[Dict[str, Callable[[object, object], object]]] = {
    'numpy': _try_encode_numpy,
    'pandas': _try_encode_pandas,
    'xarray': _try_encode_xarray,
}
# Custom type encoders registry (thread-safe mutable state)
_CUSTOM_ENCODERS: Final[_TypeEncoderMap] = {}
# Resolved encoder cache for performance (thread-safe mutable state)
_RESOLVED_ENCODERS_CACHE: Final[Dict[type, Optional[_EncoderFunc]]] = {}
# Thread-safety lock for registry and cache
_ENCODER_LOCK: Final = threading.RLock()
_SAFE_ENCODE_DYNAMIC = cast(DynamicValue, safe_encode)
_SAFE_ENCODE_DYNAMIC.register = _safe_encode_dispatcher.register
_SAFE_ENCODE_DYNAMIC.dispatch = _safe_encode_dispatcher.dispatch
_SAFE_ENCODE_DYNAMIC.registry = _safe_encode_dispatcher.registry

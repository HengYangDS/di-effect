"""Serialization engine for exceptions and complex objects.

This module provides a robust serialization mechanism supporting:
- Standard library types (datetime, pathlib, uuid, decimal, enum)
- Collections with cycle detection
- Scientific libraries (NumPy, Pandas, xarray)
- Custom type encoding via singledispatch

Design:
    - Thread-safe with minimal locking
    - Zero-overhead when no custom encoders registered

The serialization system is designed for logging, debugging, and API responses
where complex objects need to be converted to JSON-safe formats.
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
import traceback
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
from typing import Union
from typing import cast

from typing_extensions import Final
from typing_extensions import Protocol
from typing_extensions import TypeAlias
from typing_extensions import TypedDict
from typing_extensions import runtime_checkable

import di_effect_compat.patches as attrs
from di_effect_compat.constants import DEFAULT_ENCODING
from di_effect_compat.constants import DEFAULT_MAX_COLLECTION_SIZE
from di_effect_compat.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.hooks import get_global_hooks

# ============================================================================
# Public API
# ============================================================================

__all__ = [
    'SafeJSONEncoder',
    'safe_encode',
    'serialize_exception',
]

# ============================================================================
# Type Aliases
# ============================================================================

EncoderFunc: TypeAlias = Callable[[Any], Any]
TypeEncoderMap: TypeAlias = Dict[Type[Any], EncoderFunc]
ExternalLibCache: TypeAlias = Dict[str, Dict[str, Any]]

class SerializedExceptionDict(TypedDict, total=False):
    """Typed dictionary for serialized exception data.

    All fields are optional to support partial serialization (e.g., cycle detection).
    """

    type: str
    message: str
    code: Union[str, int]
    context: Dict[str, Any]
    cause: Dict[str, Any]
    traceback: str
    timestamp: str

# Generic serialized data (less precise)
SerializedDict: TypeAlias = Dict[str, Any]

# ============================================================================
# Protocols (Type-Safe Duck Typing)
# ============================================================================

@runtime_checkable
class StructuredException(Protocol):
    """Protocol for structured exceptions with context."""

    context: Mapping[str, Any]
    message: str
    code: Optional[Union[str, int]]
    timestamp: datetime.datetime
    metadata: Dict[str, Any]
    fingerprint: str

@runtime_checkable
class Shapeable(Protocol):
    """Protocol for objects with a shape attribute."""

    shape: Any

# ============================================================================
# Constants & Registry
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

# NumPy scalar type names (lazy resolution)
_NUMPY_SCALAR_TYPES: Final[FrozenSet[str]] = frozenset(
    ['integer', 'floating', 'bool_', 'complexfloating']
)

# Pandas type configurations
_PANDAS_TYPE_CONFIGS: Final[tuple] = (
    ('DataFrame', 'pd.DataFrame'),
    ('Series', 'pd.Series'),
)

# ============================================================================
# Public API: Encoding
# ============================================================================

@singledispatch
def _safe_encode_impl(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> Any:
    """Safely encode any object to a JSON-serializable format.

    """
    obj_type = type(obj)

    # Try registry encoders
    encoder = _get_encoder(obj_type)
    if encoder is not None:
        try:
            return encoder(obj)
        except (TypeError, ValueError, AttributeError, KeyError):
            pass

    # Cycle-aware object dictionary conversion (attrs only)
    if hasattr(obj, '__attrs_attrs__'):
        try:
            return _encode_collection(attrs.asdict(obj, recurse=False), _seen or set(),
                                      _max_collection_size)
        except (TypeError, AttributeError):
            pass

    return _encode_external(obj, obj_type)


def _encode_via_hooks(obj: Any, obj_type: Type[Any]) -> Optional[Any]:
    hooks = get_global_hooks()
    results = hooks.call_hook_collect('encode', obj=obj, obj_type=obj_type)
    for result in results:
        if result is not None:
            return result
    return None


def _safe_fallback(obj: Any) -> Any:
    try:
        return repr(obj)
    except Exception:
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except Exception:
            type_name = 'UnknownType'
        return f'<Unrepresentable {type_name} at {hex(obj_id)}>'


def safe_encode(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> Any:
    """Safely encode any object to a JSON-serializable format."""
    try:
        obj_type = type(obj)
        hooked = _encode_via_hooks(obj, obj_type)
        if hooked is not None:
            return hooked
        encoder = _safe_encode_impl.dispatch(obj_type)
        return encoder(obj, _seen=_seen, _max_collection_size=_max_collection_size)
    except Exception:
        return _safe_fallback(obj)


safe_encode.register = _safe_encode_impl.register  # type: ignore[attr-defined]
safe_encode.dispatch = _safe_encode_impl.dispatch  # type: ignore[attr-defined]
safe_encode.registry = _safe_encode_impl.registry  # type: ignore[attr-defined]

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
    seen = _seen or set()
    obj_id = id(obj)
    if obj_id in seen:
        return f'<CycleDetected: {type(obj).__name__} at {hex(obj_id)}>'
    return _encode_collection(obj, seen, _max_collection_size)

@_safe_encode_impl.register(datetime.datetime)
@_safe_encode_impl.register(datetime.date)
@_safe_encode_impl.register(datetime.time)
def _encode_temporal(
    obj: Any,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> str:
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
    return str(obj)

@_safe_encode_impl.register(bytes)
def _encode_bytes(
    obj: bytes,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> str:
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
    return safe_encode(obj.value, _seen=_seen, _max_collection_size=_max_collection_size)

@_safe_encode_impl.register(Exception)
def _encode_exception(
    obj: Exception,
    _seen: Optional[Set[int]] = None,
    _max_collection_size: int = DEFAULT_MAX_COLLECTION_SIZE,
) -> SerializedExceptionDict:
    return serialize_exception(obj, recursive=False, seen=_seen)  # type: ignore[return-value]

def serialize_exception(
    exc: Exception,
    recursive: bool = True,
    exclude_keys: Optional[Set[str]] = None,
    depth: int = 0,
    max_depth: int = DEFAULT_MAX_RECURSION_DEPTH,
    seen: Optional[Set[int]] = None,
    include_traceback: bool = False,
) -> SerializedExceptionDict:
    """Recursively serialize an exception into a structured dictionary."""
    seen = seen or set()
    exc_id = id(exc)

    if exc_id in seen:
        return cast(SerializedExceptionDict, {
            'type': 'CycleDetected',
            'message': f'Cycle detected: {type(exc).__name__} at {hex(exc_id)}',
        })
    seen.add(exc_id)

    exc_type = type(exc).__name__
    result: SerializedDict = {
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
                'timestamp': getattr(exc, 'timestamp',
                                     datetime.datetime.now(datetime.timezone.utc)).isoformat(),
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
            exc, exclude_keys, depth, max_depth, seen, include_traceback
        )
        if chain:
            result['cause'] = chain

    return result  # type: ignore[return-value]

# ============================================================================
# Internal Helpers
# ============================================================================

def _extract_exception_chain(
    exc: Exception,
    exclude_keys: Optional[Set[str]],
    depth: int,
    max_depth: int,
    seen: Set[int],
    include_traceback: bool,
) -> Optional[SerializedExceptionDict]:
    """Extract exception chain (cause or context) recursively.

    Returns None if no chain exists or max depth reached.
    """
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

def _safe_getattr(obj: Any, name: str, fallback: Any = None) -> Any:
    try:
        return getattr(obj, name, fallback)
    except (AttributeError, TypeError):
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

def _get_external_lib_type(lib_name: str, type_name: str, lib: Any) -> Optional[Type[Any]]:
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
        try:
            total = len(obj)
        except (TypeError, AttributeError):
            total = 'unknown'
        res_list.append(f'... (truncated, {total} items total)')

    return res_list

# ============================================================================
# External Library Support
# ============================================================================

def _try_encode_numpy(obj: Any, np: Any) -> Any:
    """Try to encode NumPy objects."""
    ndarray_t = _get_external_lib_type('numpy', 'ndarray', np)
    if ndarray_t and isinstance(obj, ndarray_t):
        shape = _safe_getattr(obj, 'shape', 'unknown')
        dtype = _safe_getattr(obj, 'dtype', 'unknown')
        return f'np.ndarray(shape={shape}, dtype={dtype})'

    cache = _EXTERNAL_LIB_TYPES['numpy']
    if '_scalars' not in cache:
        cache['_scalars'] = tuple(
            filter(None, (_get_external_lib_type('numpy', tn, np) for tn in _NUMPY_SCALAR_TYPES))
        )

    scalars = cache['_scalars']
    if scalars and isinstance(obj, scalars):
        try:
            return obj.item()
        except (ValueError, TypeError, AttributeError):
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
                return f'pd.Series(name={name}, shape={shape})'
            return f'{prefix}(shape={shape})'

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
        return f'xr.DataArray(name={name}, dims={dims}, shape={shape})'

    ds_t = _get_external_lib_type('xarray', 'Dataset', xr)
    if ds_t and isinstance(obj, ds_t):
        dims = dict(_safe_getattr(obj, 'dims', {}))
        return f'xr.Dataset(dims={dims})'

    return obj

# External library encoder registry (Dict for O(1) lookup - hot path optimization)
_EXTERNAL_ENCODERS: Final[Dict[str, Callable[[Any, Any], Any]]] = {
    'numpy': _try_encode_numpy,
    'pandas': _try_encode_pandas,
    'xarray': _try_encode_xarray,
}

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
                        _RESOLVED_ENCODERS_CACHE[target_type] = functools.partial(encoder_func,
                                                                                  lib=lib)
                    return res
            except (TypeError, ValueError, AttributeError):
                pass

    if isinstance(obj, Shapeable):
        try:
            shape = obj.shape
            type_name = type(obj).__name__
            return f'{type_name}(shape={shape})'
        except (TypeError, AttributeError, ValueError):
            pass

    try:
        return repr(obj)
    except (TypeError, ValueError, AttributeError, RuntimeError):
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except (TypeError, AttributeError):
            type_name = 'UnknownType'
        return f'<Unrepresentable {type_name} at {hex(obj_id)}>'

# ============================================================================
# JSON Encoder Integration
# ============================================================================

class SafeJSONEncoder(json.JSONEncoder):
    """JSON encoder that uses safe_encode for complex objects."""

    def default(self, o: Any) -> Any:
        """Use safe_encode for objects not handled by the base encoder."""
        # noinspection PyBroadException
        try:
            return safe_encode(o)
        except Exception:
            return super().default(o)

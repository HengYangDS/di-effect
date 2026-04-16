"""External library adapters for serde encoding.

Responsibility: Encode optional external library objects without hard deps.
Usage: Internal only; invoked by safe_encode for external types.
Boundary: No JSON encoding or public API exposure.
"""

# ============================================================================
# Imports
# ============================================================================

import functools
import sys
from typing import Any
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import Optional
from typing import Type
from typing import cast

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_ACCESS_EXCEPTIONS = (AttributeError, TypeError)
_FALLBACK_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_EXTERNAL_ENCODE_EXCEPTIONS = (TypeError, ValueError, AttributeError)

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
# Private Helpers
# ============================================================================


def _safe_getattr(obj: Any, name: str, fallback: Any = None) -> Any:
    """Return safe getattr.

    Args:
        obj (Any): Input obj.
        name (str): Item name.
        fallback (Any): Input fallback.

    Returns:
        Any: Computed result.
    """
    try:
        return getattr(obj, name, fallback)
    except _ACCESS_EXCEPTIONS:
        return fallback


def _get_external_lib_type(
    lib_name: str,
    type_name: str,
    lib: Any,
) -> Optional[Type[Any]]:
    """Get and cache a type from an external library.

    Args:
        lib_name (str): Input lib name.
        type_name (str): Input type name.
        lib (Any): Input lib.

    Returns:
        Optional[Type[Any]]: Computed result.
    """
    cache = _EXTERNAL_LIB_TYPES[lib_name]
    if type_name not in cache:
        cache[type_name] = _safe_getattr(lib, type_name)
    return cast(Optional[Type[Any]], cache[type_name])


def _try_encode_numpy(obj: Any, np: Any) -> Any:
    """Try to encode NumPy objects.

    Args:
        obj (Any): Input obj.
        np (Any): Input np.

    Returns:
        Any: Computed result.
    """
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
    """Try to encode Pandas objects.

    Args:
        obj (Any): Input obj.
        pd (Any): Input pd.

    Returns:
        Any: Computed result.
    """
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
    """Try to encode xarray objects.

    Args:
        obj (Any): Input obj.
        xr (Any): Input xr.

    Returns:
        Any: Computed result.
    """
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


def _load_serde_core() -> Optional[Any]:
    """Return the serde core module if available.

    Returns:
        Optional[Any]: Computed result.
    """
    try:
        import di_effect_core.serde as serde_core
    except ImportError:
        return None
    return serde_core


def _cache_resolved_encoder(
    serde_core: Any,
    target_type: Type[Any],
    encoder_func: Callable[[Any, Any], Any],
    lib: Any,
) -> None:
    """Cache a resolved external encoder in serde core.

    Args:
        serde_core (Any): Input serde core.
        target_type (Type[Any]): Input target type.
        encoder_func (Callable[[Any, Any], Any]): Input encoder func.
        lib (Any): Input lib.
    """
    if serde_core is None:
        return
    try:
        lock = serde_core._ENCODER_LOCK
        cache = serde_core._RESOLVED_ENCODERS_CACHE
    except AttributeError:
        return
    with lock:
        cache[target_type] = functools.partial(encoder_func, lib=lib)


def _encode_shapeable(obj: Any, serde_core: Any) -> Optional[str]:
    """Encode objects that expose a shape attribute.

    Args:
        obj (Any): Input obj.
        serde_core (Any): Input serde core.

    Returns:
        Optional[str]: Computed result.
    """
    shapeable = getattr(serde_core, 'Shapeable', None) if serde_core is not None else None
    if shapeable is None:
        return None
    try:
        is_shapeable = isinstance(obj, shapeable)
    except _EXTERNAL_ENCODE_EXCEPTIONS:
        return None
    if not is_shapeable:
        return None
    try:
        shape = obj.shape
        type_name = type(obj).__name__
        return '{0}(shape={1})'.format(type_name, shape)
    except _EXTERNAL_ENCODE_EXCEPTIONS:
        return None


def _encode_external_libs(
    obj: Any,
    target_type: Type[Any],
    serde_core: Any,
) -> Optional[Any]:
    """Try external library encoders.

    Args:
        obj (Any): Input obj.
        target_type (Type[Any]): Input target type.
        serde_core (Any): Input serde core.

    Returns:
        Optional[Any]: Computed result.
    """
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


def _fallback_repr(obj: Any) -> Any:
    """Return a safe repr fallback.

    Args:
        obj (Any): Input obj.

    Returns:
        Any: Computed result.
    """
    try:
        return repr(obj)
    except _FALLBACK_EXCEPTIONS:
        obj_id = id(obj)
        try:
            type_name = type(obj).__name__
        except _ACCESS_EXCEPTIONS:
            type_name = 'UnknownType'
        return '<Unrepresentable {0} at {1}>'.format(type_name, hex(obj_id))


def _encode_external(obj: Any, obj_type: Optional[Type[Any]] = None) -> Any:
    """Attempt to encode an object from external libraries with caching.

    Args:
        obj (Any): Input obj.
        obj_type (Optional[Type[Any]]): Input obj type.

    Returns:
        Any: Computed result.
    """
    target_type = obj_type or type(obj)
    serde_core = _load_serde_core()

    encoded = _encode_external_libs(obj, target_type, serde_core)
    if encoded is not None:
        return encoded

    shape_encoded = _encode_shapeable(obj, serde_core)
    if shape_encoded is not None:
        return shape_encoded

    return _fallback_repr(obj)


# ============================================================================
# Module State
# ============================================================================

# External library types cache (lazy-loaded for performance)
_EXTERNAL_LIB_TYPES: Final[Dict[str, Dict[str, Any]]] = {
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

"""Shared helpers for dynamic optional SDK boundaries.

Responsibility: Keep optional SDK imports, calls, and signature probing at runtime edges.
Usage: Import from adapters before touching optional third-party SDK objects.
Boundary: No domain projection, lifecycle, or provider-specific behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import inspect
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic

# ============================================================================
# Public API
# ============================================================================


def import_sdk(module_name: str, *, label: str) -> DynamicValue:
    """Import one optional SDK module as a dynamic boundary value."""
    try:
        return as_dynamic(importlib.import_module(module_name))
    except ImportError as exc:
        raise ImportError(f'{label} import failed: {exc}') from exc


def optional_sdk_attr(value: object, name: str) -> Optional[DynamicValue]:
    """Return an optional SDK attribute as a dynamic boundary value."""
    attr = getattr(value, name, None)
    if attr is None:
        return None
    return as_dynamic(attr)


def sdk_module_name(module: object) -> str:
    """Return a dynamic SDK module name when available."""
    return str(getattr(module, '__name__', '') or '')


def call_sdk(value: object, *args: object, **kwargs: object) -> object:
    """Call one SDK value after narrowing the dynamic boundary."""
    return cast(Callable[..., object], value)(*args, **kwargs)


def construct_or_return(factory: object) -> object:
    """Construct SDK helper objects while tolerating constant-style stubs."""
    try:
        return call_sdk(factory)
    except TypeError:
        return factory


def optional_int(value: object, *, field: str) -> Optional[int]:
    """Return an optional integer from dynamic policy values."""
    if value is None:
        return None
    try:
        return int(as_dynamic(value))
    except (TypeError, ValueError) as exc:
        raise TypeError(f'{field} must be an integer-compatible value') from exc


def signature_parameters(target: object) -> Tuple[str, ...]:
    """Return target signature parameter names when available."""
    try:
        signature = inspect.signature(cast(Callable[..., object], target))
    except (TypeError, ValueError):
        return ()
    return tuple(signature.parameters)


def supported_kwargs(
    target: object,
    values: Mapping[str, object],
    *,
    drop_none: bool = False,
) -> Mapping[str, object]:
    """Filter kwargs to those accepted by the target callable when needed."""
    filtered = {key: value for key, value in values.items() if not drop_none or value is not None}
    try:
        signature = inspect.signature(cast(Callable[..., object], target))
    except (TypeError, ValueError):
        return filtered
    if any(param.kind == inspect.Parameter.VAR_KEYWORD for param in signature.parameters.values()):
        return filtered
    return {key: value for key, value in filtered.items() if key in signature.parameters}

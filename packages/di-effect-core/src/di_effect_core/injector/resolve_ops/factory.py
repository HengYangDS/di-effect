"""Factory helpers for injector resolution.

Responsibility: Build constructor factories and create instances.
Usage: Used by resolve operations for instantiation.
Boundary: No registry mutations.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Tuple
from typing import Type

from di_effect_core.exceptions.contract import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.markers import kinds
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.registry.registration import Registration
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.typing.utils import get_type_hints_cached

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_instance',
    'build_ctor_factory',
]

# ============================================================================
# Types and Constants
# ============================================================================

_POST_INIT_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def create_instance(_injector: 'Injector', _key: DepKey, reg: Registration) -> Any:
    instance = reg.factory()
    if hasattr(instance, '__post_init__'):
        try:
            instance.__post_init__()  # type: ignore[attr-defined]
        except _POST_INIT_EXCEPTIONS as exc:
            raise ContractError(f'post_init failed: {exc}') from exc
    return instance


def build_ctor_factory(
    injector: 'Injector',
    cls: Type[Any],
) -> Tuple[Callable[[], Any], Mapping[str, Any]]:
    init_sig = inspect.signature(cls.__init__)
    hints = get_type_hints_cached(cls.__init__)

    dep: Dict[str, Any] = {}
    for name, param in init_sig.parameters.items():
        if name in ('self', 'cls'):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if name not in hints:
            continue
        param_type = hints[name]
        spec = parse_param_annotation(name, param_type)
        if spec.kind not in (kinds.KIND_INJECT, kinds.KIND_VALUE, kinds.KIND_CONFIG):
            continue
        target = spec.target
        if spec.kind == kinds.KIND_INJECT and spec.lazy and isinstance(target, type):
            target = Lazy[target]  # type: ignore[valid-type]
        if target is None:
            continue
        dep[name] = target

    def factory() -> Any:
        from di_effect_core.injector.resolve_ops.resolve import resolve_dependency

        resolved = {name: resolve_dependency(injector, dep_type) for name, dep_type in dep.items()}
        return cls(**resolved)

    return factory, dep

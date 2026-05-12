"""Runtime compatibility for typing_extensions.dataclass_transform.

Responsibility: Keep modern dataclass_transform spelling usable on py36-era typing_extensions.
Usage: Import before declaring attrs compatibility decorators.
Boundary: Runtime keyword compatibility only; no attrs behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Tuple
from typing import Type
from typing import TypeVar
from typing import Union
from typing import cast

import typing_extensions

# ============================================================================
# Types and Constants
# ============================================================================

_FieldSpecifier = Union[Type[Any], Callable[..., Any]]
_Decorated = TypeVar('_Decorated')

# ============================================================================
# Private Helpers
# ============================================================================


def _install_field_specifiers_compat() -> bool:
    """Install field_specifiers keyword support when only field_descriptors exists."""
    dataclass_transform_function = cast(Any, typing_extensions.dataclass_transform)
    try:
        dataclass_transform_function(field_specifiers=())
        return True
    except TypeError:
        pass

    def dataclass_transform(
        *,
        eq_default: bool = True,
        order_default: bool = False,
        kw_only_default: bool = False,
        frozen_default: bool = False,
        field_specifiers: Tuple[_FieldSpecifier, ...] = (),
        **kwargs: object,
    ) -> Callable[[_Decorated], _Decorated]:
        if field_specifiers and 'field_descriptors' not in kwargs:
            kwargs['field_descriptors'] = field_specifiers
        if frozen_default:
            kwargs['frozen_default'] = frozen_default
        return cast(
            Callable[[_Decorated], _Decorated],
            dataclass_transform_function(
                eq_default=eq_default,
                order_default=order_default,
                kw_only_default=kw_only_default,
                **kwargs,
            ),
        )

    typing_extensions.dataclass_transform = cast(Any, dataclass_transform)
    return True


# ============================================================================
# Module State
# ============================================================================

FIELD_SPECIFIERS_READY = _install_field_specifiers_compat()

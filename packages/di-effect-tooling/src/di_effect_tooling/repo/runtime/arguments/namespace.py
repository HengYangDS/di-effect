"""Runtime argument namespace helpers.

Responsibility: provide a lightweight dynamic namespace for prepared runtime payloads.
Usage: instantiate ``RuntimeNamespace(**values)`` in runtime defaults and command adapters.
Boundary: attribute storage and namespace coercion only; no CLI, config-file, or environment parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_foundation.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


class RuntimeNamespace:
    """Dynamic attribute namespace for runtime argument payloads."""

    def __init__(self, **values: object) -> None:
        """Populate this namespace from keyword values."""
        vars(self).update(values)

    def __getattr__(self, name: str) -> DynamicValue:
        """Expose dynamically populated attributes to static checkers."""
        raise AttributeError(name)

    def __setattr__(self, name: str, value: object) -> None:
        """Store one dynamic attribute value."""
        vars(self)[name] = value


def require_runtime_namespace(value: object) -> RuntimeNamespace:
    """Return a runtime namespace or raise a boundary error."""
    if isinstance(value, RuntimeNamespace):
        return value
    if isinstance(value, Mapping):
        return RuntimeNamespace(**_string_key_values(cast(Mapping[object, object], value)))
    values = getattr(value, '__dict__', None)
    if isinstance(values, Mapping):
        return RuntimeNamespace(**_string_key_values(values))
    raise TypeError(f'Expected RuntimeNamespace, got {type(value).__name__}')


# ============================================================================
# Private Helpers
# ============================================================================


def _string_key_values(values: Mapping[object, object]) -> Mapping[str, object]:
    return {str(key): item for key, item in values.items()}

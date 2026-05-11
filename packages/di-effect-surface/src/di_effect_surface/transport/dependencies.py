"""Surface transport optional-dependency resolution.

Responsibility: build optional dependency probes from canonical transport descriptors.
Usage: import from transport helpers and focused dependency tests.
Boundary: lazy dependency probing only; no transport SDK imports or session/channel behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_optional
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_core.optional.dependencies import (
    build_optional_dependency_probe_mapping_from_records,
)
from di_effect_surface.transport.registry import transport_descriptor
from di_effect_surface.transport.registry import transport_ids

# ============================================================================
# Public API
# ============================================================================


def transport_dependency_probe(transport: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one surface transport."""
    transport_key = transport_descriptor(transport).transport_id
    return _TRANSPORT_DEPENDENCIES[transport_key]


def transport_optional_dependency(transport: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one surface transport."""
    return transport_dependency_probe(transport).optional_dependency


def transport_available(transport: str, override: Optional[bool] = None) -> bool:
    """Return whether one surface transport optional dependency is available."""
    return optional_available(transport_optional_dependency(transport), override)


def require_transport_dependency(
    transport: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one surface transport optional dependency with normalized errors."""
    descriptor = transport_descriptor(transport)
    return require_optional(
        transport_optional_dependency(descriptor.transport_id),
        feature=feature or descriptor.transport_id,
        label=label or descriptor.transport_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_TRANSPORT_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    (transport_descriptor(transport) for transport in transport_ids()),
    dependency_id_attr='transport_id',
)

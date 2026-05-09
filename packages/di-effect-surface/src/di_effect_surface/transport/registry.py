"""Canonical surface transport dependency registry.

Responsibility: hold optional transport package facts for surface adapters.
Usage: import from transport modules, optional dependency helpers, and drift tests.
Boundary: static dependency metadata only; no transport SDK imports or lifecycle behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

TRANSPORT_GRPC = 'grpc'
TRANSPORT_MCP = 'mcp'

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransportDependency:
    """Surface transport optional dependency descriptor."""

    transport_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def transport_ids() -> Tuple[str, ...]:
    """Return canonical surface transport ids."""
    return registry_ids(_TRANSPORTS)


def transport_descriptor(transport: str) -> TransportDependency:
    """Return one surface transport dependency descriptor."""
    return registry_record(_TRANSPORTS, transport, field='transport')


def transport_requirement(transport: str) -> str:
    """Return the optional dependency requirement for one surface transport."""
    return registry_requirement(_TRANSPORTS, transport, field='transport')


# ============================================================================
# Module State
# ============================================================================

_TRANSPORTS: Mapping[str, TransportDependency] = {
    TRANSPORT_GRPC: TransportDependency(
        transport_id=TRANSPORT_GRPC,
        package=ecosystem_optional_dependency_descriptor(
            'grpcio',
            dependency_id=TRANSPORT_GRPC,
            optional_extra=TRANSPORT_GRPC,
        ),
        capabilities=('client.channel', 'request.context'),
    ),
    TRANSPORT_MCP: TransportDependency(
        transport_id=TRANSPORT_MCP,
        package=ecosystem_optional_dependency_descriptor(
            'mcp',
            dependency_id=TRANSPORT_MCP,
            optional_extra=TRANSPORT_MCP,
        ),
        capabilities=('client.session',),
    ),
}

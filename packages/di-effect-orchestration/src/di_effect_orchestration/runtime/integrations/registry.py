"""Canonical orchestration integration registry.

Responsibility: hold non-provider orchestration integration facts shared by stream/reactive helpers.
Usage: import from stream adapters, optional dependency helpers, and drift tests.
Boundary: static integration metadata only; no broker, reactive, or provider SDK imports.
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

INTEGRATION_KAFKA = 'kafka'
INTEGRATION_RABBITMQ = 'rabbitmq'
INTEGRATION_RX = 'rx'
INTEGRATION_TEMPORAL = 'temporal'

# ============================================================================
# Public API
# ============================================================================


@frozen
class OrchestrationIntegration:
    """Integration facts for orchestration-adjacent optional SDKs."""

    integration_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def integration_ids() -> Tuple[str, ...]:
    """Return canonical orchestration integration ids."""
    return registry_ids(_INTEGRATIONS)


def integration_descriptor(integration: str) -> OrchestrationIntegration:
    """Return one integration descriptor."""
    return registry_record(_INTEGRATIONS, integration, field='integration')


def integration_requirement(integration: str) -> str:
    """Return the optional dependency requirement for one integration."""
    return registry_requirement(_INTEGRATIONS, integration, field='integration')


# ============================================================================
# Module State
# ============================================================================

_INTEGRATIONS: Mapping[str, OrchestrationIntegration] = {
    INTEGRATION_KAFKA: OrchestrationIntegration(
        integration_id=INTEGRATION_KAFKA,
        package=ecosystem_optional_dependency_descriptor(
            'kafka-python',
            dependency_id=INTEGRATION_KAFKA,
            optional_extra=INTEGRATION_KAFKA,
        ),
        capabilities=('stream.consumer', 'stream.producer', 'trigger.source'),
    ),
    INTEGRATION_RABBITMQ: OrchestrationIntegration(
        integration_id=INTEGRATION_RABBITMQ,
        package=ecosystem_optional_dependency_descriptor(
            'pika',
            dependency_id=INTEGRATION_RABBITMQ,
            optional_extra=INTEGRATION_RABBITMQ,
        ),
        capabilities=('stream.connection', 'message.bus'),
    ),
    INTEGRATION_RX: OrchestrationIntegration(
        integration_id=INTEGRATION_RX,
        package=ecosystem_optional_dependency_descriptor(
            'rx',
            dependency_id=INTEGRATION_RX,
            optional_extra=INTEGRATION_RX,
        ),
        capabilities=('reactive.observable', 'backpressure'),
    ),
    INTEGRATION_TEMPORAL: OrchestrationIntegration(
        integration_id=INTEGRATION_TEMPORAL,
        package=ecosystem_optional_dependency_descriptor(
            'temporalio',
            dependency_id=INTEGRATION_TEMPORAL,
            optional_extra=INTEGRATION_TEMPORAL,
        ),
        capabilities=('durable.execution', 'schedule.client', 'workflow.worker'),
    ),
}

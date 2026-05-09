"""RabbitMQ adapter helpers for di-effect.

Responsibility: Adapt rabbitMQ adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_orchestration.runtime.integrations.dependencies import require_integration_dependency
from di_effect_orchestration.runtime.integrations.registry import INTEGRATION_RABBITMQ

# ============================================================================
# Public API
# ============================================================================


def create_rabbitmq_connection(
    url: str,
    *,
    module: Optional[object] = None,
) -> object:
    """Create a RabbitMQ connection using pika."""
    url = normalize_non_empty_str(url, field='url')
    driver = require_integration_dependency(
        INTEGRATION_RABBITMQ,
        feature='rabbitmq',
        label='rabbitmq',
        module=module,
    )
    params_class = getattr(driver, 'URLParameters', None)
    connection_class = getattr(driver, 'BlockingConnection', None)
    params_class = require_callable(params_class, message='pika URLParameters not callable')
    connection_class = require_callable(
        connection_class, message='pika BlockingConnection not callable'
    )
    params = params_class(url)
    return connection_class(params)

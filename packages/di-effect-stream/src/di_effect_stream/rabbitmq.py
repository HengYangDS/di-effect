"""RabbitMQ adapter helpers for di-effect.

Responsibility: Adapt rabbitMQ adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_RABBITMQ = optional('pika')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_rabbitmq_connection',
]

# ============================================================================
# Public API
# ============================================================================


def create_rabbitmq_connection(
    url: str,
    *,
    module: Optional[object] = None,
) -> Any:
    """Create a RabbitMQ connection using pika.

    Args:
        url (str): RabbitMQ connection URL.
        module (Optional[object]): Optional pika module override.

    Returns:
        Any: RabbitMQ connection object.
    """
    url = normalize_non_empty_str(url, field='url')
    driver = module or _RABBITMQ.require('rabbitmq')
    params_class = getattr(driver, 'URLParameters', None)
    connection_class = getattr(driver, 'BlockingConnection', None)
    params_class = require_callable(params_class, message='pika URLParameters not callable')
    connection_class = require_callable(
        connection_class, message='pika BlockingConnection not callable'
    )
    params = params_class(url)
    return connection_class(params)

"""RabbitMQ adapter helpers for di-effect."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_rabbitmq_connection',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RABBITMQ = optional('pika')

# ============================================================================
# Public API
# ============================================================================


def create_rabbitmq_connection(
    url: str,
    *,
    module: Optional[object] = None,
) -> Any:
    """Create a RabbitMQ connection using pika."""
    url = normalize_non_empty_str(url, field='url')
    driver = module or _RABBITMQ.require('rabbitmq')
    params_class = getattr(driver, 'URLParameters', None)
    connection_class = getattr(driver, 'BlockingConnection', None)
    if not callable(params_class):
        raise AttributeError('pika URLParameters not callable')  # noqa: TRY004
    if not callable(connection_class):
        raise AttributeError('pika BlockingConnection not callable')  # noqa: TRY004
    params = params_class(url)
    return connection_class(params)

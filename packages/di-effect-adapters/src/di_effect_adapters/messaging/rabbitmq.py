"""RabbitMQ clients.

Responsibility: Create RabbitMQ connections through pika.
Usage: Import to open a blocking RabbitMQ connection from an AMQP URL.
Boundary: Connection construction only; no channel, queue or consumer management.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.integrations.dependencies import require_adapter_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_RABBITMQ
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def create_rabbitmq_connection(
    url: str,
    *,
    module: object | None = None,
) -> object:
    """Create a blocking RabbitMQ connection using pika."""
    url = normalize_non_empty_str(url, field="url")
    driver = require_adapter_dependency(
        DEPENDENCY_RABBITMQ,
        feature="rabbitmq",
        label="rabbitmq",
        module=module,
    )
    params_class = getattr(driver, "URLParameters", None)
    connection_class = getattr(driver, "BlockingConnection", None)
    params_class = require_callable(params_class, message="pika URLParameters not callable")
    connection_class = require_callable(
        connection_class, message="pika BlockingConnection not callable"
    )
    return connection_class(params_class(url))

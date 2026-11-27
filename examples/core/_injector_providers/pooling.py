"""Connection pool placeholder for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from examples._runtime.output import example_module_output

# ============================================================================
# Public API
# ============================================================================


class ConnectionPool:
    """Simple connection pool placeholder."""

    def __init__(self, host: str, port: int, max_connections: int) -> None:
        self.host = host
        self.port = port
        self.max_connections = max_connections
        example_module_output(__name__).info(
            "connection_pool_created",
            host=host,
            port=port,
            max_connections=max_connections,
        )

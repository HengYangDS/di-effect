"""Protocol interfaces for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from typing import TypeVar

from typing_extensions import Protocol

# ============================================================================
# Types and Constants
# ============================================================================

ConfigT = TypeVar('ConfigT')
DatabaseT = TypeVar('DatabaseT')

# ============================================================================
# Public API
# ============================================================================


class DatabaseConfig(Protocol):
    """Database configuration protocol."""

    @property
    def connection_string(self) -> str:
        """Get connection string."""
        ...


class Database(Protocol):
    """Database protocol."""

    def connect(self) -> str:
        """Connect to database."""
        ...

    def query(self, sql: str) -> str:
        """Execute query."""
        ...

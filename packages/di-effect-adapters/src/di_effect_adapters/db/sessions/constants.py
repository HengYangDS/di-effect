"""Session scope constants for database integrations.

Responsibility: Define default scope keys for sessions and connections.
Usage: Use when binding database resources to scopes.
Boundary: No scope management or pooling logic.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_SESSION_KEY',
    'DEFAULT_CONNECTION_KEY',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SESSION_KEY = 'db.session'
DEFAULT_CONNECTION_KEY = 'db.connection'

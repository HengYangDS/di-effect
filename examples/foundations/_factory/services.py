"""Services for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.markers.injection import Inject

from examples.foundations._factory.interfaces import Database

# ============================================================================
# Public API
# ============================================================================


class DataService:
    """Service that uses database via factory."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
        print('[DataService] Created')

    def process(self) -> str:
        """Process data."""
        connection = self.db.connect()
        result = self.db.query('SELECT * FROM users')
        return f'{connection}\n  {result}'

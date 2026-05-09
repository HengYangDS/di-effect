"""Services for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_core.markers.injection import Inject
from examples._runtime.output import example_output
from examples.foundations._factory.interfaces import Database

# ============================================================================
# Public API
# ============================================================================


class DataService:
    """Service that uses database via factory."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
        example_output('di-effect.examples.factory').info('data_service_created')

    def process(self) -> str:
        """Process data."""
        connection = self.db.connect()
        result = self.db.query(build_select_sql('users', ['*']))
        return f'{connection}\n  {result}'

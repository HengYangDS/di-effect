"""Services for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.markers.injection import Inject
from examples._shared.output import ExampleOutput
from examples.foundations._factory.interfaces import Database

# ============================================================================
# Public API
# ============================================================================


class DataService:
    """Service that uses database via factory."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
        _output().info('data_service_created')

    def process(self) -> str:
        """Process data."""
        connection = self.db.connect()
        result = self.db.query('SELECT * FROM users')
        return f'{connection}\n  {result}'


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ExampleOutput:
    return ExampleOutput('di-effect.examples.factory')

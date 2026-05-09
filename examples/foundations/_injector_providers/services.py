"""Application service for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_core.markers.injection import Inject
from examples._runtime.output import example_module_output
from examples.foundations._injector_providers.caching import Cache
from examples.foundations._injector_providers.database import DatabaseConnection

# ============================================================================
# Public API
# ============================================================================


class DataService:
    """Service that uses both database and cache."""

    def __init__(self, db: Inject[DatabaseConnection], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache
        example_module_output(__name__).info('data_service_created')

    def get_data(self, key: str) -> str:
        """Get data with cache-aside pattern."""
        cached = self.cache.get(key)
        if cached:
            example_module_output(__name__).info('data_service_cache_hit', key=key)
            return cached

        example_module_output(__name__).info('data_service_cache_miss', key=key)
        sql = append_where_clause(
            build_select_sql('data', ['*']),
            [build_where_equal('key', placeholder=repr(key))],
        )
        result = self.db.query(sql)
        self.cache.set(key, result)
        return result

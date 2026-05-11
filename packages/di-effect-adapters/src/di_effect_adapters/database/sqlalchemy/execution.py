"""SQLAlchemy execution surface.

Responsibility: Provide SQL execution utilities backed by a SQLAlchemy engine.
Usage: Use to execute or fetch SQL through a SQLAlchemy engine.
Boundary: No engine creation, sessionmaker creation, or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_adapters.database.sql.execution.loading import read_sql_file
from di_effect_adapters.database.sqlalchemy.driver import resolve_text
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemyExecutor:
    """SQL executor backed by a SQLAlchemy engine."""

    engine: DynamicValue
    module: Optional[DynamicValue] = None

    def _resolve_text(self) -> DynamicValue:
        """Resolve the SQLAlchemy text constructor."""
        return resolve_text(self.module)

    @staticmethod
    def _normalize_params(params: Optional[Mapping[str, object]]) -> Mapping[str, object]:
        """Normalize SQL parameter mappings."""
        if params is None:
            return {}
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        return dict(params)

    def execute_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        """Execute a SQL statement."""
        normalized_sql = normalize_non_empty_str(sql, field='sql')
        normalized_params = self._normalize_params(params)
        text = self._resolve_text()
        with self.engine.begin() as connection:
            result = connection.execute(text(normalized_sql), normalized_params)
        return getattr(result, 'rowcount', None)

    def fetch_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        """Execute a SQL query and fetch results."""
        normalized_sql = normalize_non_empty_str(sql, field='sql')
        normalized_params = self._normalize_params(params)
        text = self._resolve_text()
        with self.engine.connect() as connection:
            result = connection.execute(text(normalized_sql), normalized_params)
            fetchall = getattr(result, 'fetchall', None)
            if callable(fetchall):
                return fetchall()
            all_rows = getattr(result, 'all', None)
            if callable(all_rows):
                return all_rows()
        raise AttributeError('sqlalchemy result fetch method not found')

    def execute_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file."""
        return self.execute_sql(read_sql_file(path), params)

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file and fetch results."""
        return self.fetch_sql(read_sql_file(path), params)


def create_sqlalchemy_executor(
    engine: DynamicValue,
    *,
    module: Optional[DynamicValue] = None,
) -> SqlAlchemyExecutor:
    """Create a SQLAlchemy-backed executor."""
    return SqlAlchemyExecutor(engine=engine, module=module)

"""SQLAlchemy execution surface.

Responsibility: Provide SQL execution utilities backed by a SQLAlchemy engine.
Usage: Use to execute or fetch SQL through a SQLAlchemy engine.
Boundary: No engine creation, sessionmaker creation, or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager

from attrs import frozen

from di_effect_adapters.database.sql.execution.loading import read_sql_file
from di_effect_adapters.database.sqlalchemy.driver import resolve_text
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemyExecutor:
    """SQL executor backed by a SQLAlchemy engine."""

    engine: DynamicValue
    module: DynamicValue | None = None
    connection: DynamicValue | None = None

    @contextmanager
    def transaction(self) -> Generator[SqlAlchemyExecutor]:
        """Run statements on one connection inside a transaction."""
        if self.connection is not None:
            yield self
            return
        with self.engine.begin() as connection:
            yield SqlAlchemyExecutor(
                engine=self.engine,
                module=self.module,
                connection=connection,
            )

    def _resolve_text(self) -> DynamicValue:
        """Resolve the SQLAlchemy text constructor."""
        return resolve_text(self.module)

    @staticmethod
    def _normalize_params(params: Mapping[str, object] | None) -> Mapping[str, object]:
        """Normalize SQL parameter mappings."""
        if params is None:
            return {}
        if not isinstance(params, Mapping):
            raise TypeError("params must be a mapping")
        return dict(params)

    def execute_sql(self, sql: str, params: Mapping[str, object] | None = None) -> object:
        """Execute a SQL statement."""
        normalized_sql = normalize_non_empty_str(sql, field="sql")
        normalized_params = self._normalize_params(params)
        text = self._resolve_text()
        if self.connection is not None:
            result = self.connection.execute(text(normalized_sql), normalized_params)
            return getattr(result, "rowcount", None)
        with self.engine.begin() as connection:
            result = connection.execute(text(normalized_sql), normalized_params)
        return getattr(result, "rowcount", None)

    def fetch_sql(self, sql: str, params: Mapping[str, object] | None = None) -> object:
        """Execute a SQL query and fetch results."""
        normalized_sql = normalize_non_empty_str(sql, field="sql")
        normalized_params = self._normalize_params(params)
        text = self._resolve_text()
        if self.connection is not None:
            return _fetch_rows(self.connection.execute(text(normalized_sql), normalized_params))
        with self.engine.connect() as connection:
            return _fetch_rows(connection.execute(text(normalized_sql), normalized_params))

    def execute_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file."""
        return self.execute_sql(read_sql_file(path), params)

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file and fetch results."""
        return self.fetch_sql(read_sql_file(path), params)


def create_sqlalchemy_executor(
    engine: DynamicValue,
    *,
    module: DynamicValue | None = None,
) -> SqlAlchemyExecutor:
    """Create a SQLAlchemy-backed executor."""
    return SqlAlchemyExecutor(engine=engine, module=module)


def _fetch_rows(result: object) -> object:
    """Return every row of one SQLAlchemy result."""
    fetchall = getattr(result, "fetchall", None)
    if callable(fetchall):
        return fetchall()
    all_rows = getattr(result, "all", None)
    if callable(all_rows):
        return all_rows()
    raise AttributeError("sqlalchemy result fetch method not found")

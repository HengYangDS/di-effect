"""SQLAlchemy executor helpers for di-effect.

Responsibility: Provide SQL execution utilities backed by SQLAlchemy engines.
Usage: Use to execute or fetch SQL via a SQLAlchemy engine.
Boundary: No engine/session factory creation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional import require_callable
from di_effect_adapters.db.sql import read_sql_file
from di_effect_adapters.db.sqlalchemy._shared import _SQLALCHEMY

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SqlAlchemyExecutor',
    'create_sqlalchemy_executor',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemyExecutor:
    """SQL executor backed by a SQLAlchemy engine.

    Attributes:
        engine (Any): Stored engine.
        module (Optional[object]): Stored module.
    """

    engine: Any
    module: Optional[object] = None

    def _resolve_text(self) -> Any:
        """Resolve text.

        Returns:
            Any: Computed result.
        """
        driver = self.module or _SQLALCHEMY.require('sqlalchemy')
        return require_callable(
            getattr(driver, 'text', None),
            message='sqlalchemy text not found',
        )

    @staticmethod
    def _normalize_params(params: Optional[Mapping[str, object]]) -> Mapping[str, object]:
        """Normalize params.

        Args:
            params (Optional[Mapping[str, object]]): Input params.

        Returns:
            Mapping[str, object]: Computed result.

        Raises:
            TypeError: Raised when the operation fails.
        """
        if params is None:
            return {}
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        return dict(params)

    def execute_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        """Execute a SQL statement.

        Args:
            sql (str): SQL statement to execute.
            params (Optional[Mapping[str, object]]): Optional parameter mapping.

        Returns:
            object: Row count if available, otherwise `None`.
        """
        sql = normalize_non_empty_str(sql, field='sql')
        params = self._normalize_params(params)
        text = self._resolve_text()
        with self.engine.begin() as connection:
            result = connection.execute(text(sql), params)
        return getattr(result, 'rowcount', None)

    def fetch_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        """Execute a SQL query and fetch results.

        Args:
            sql (str): SQL statement to execute.
            params (Optional[Mapping[str, object]]): Optional parameter mapping.

        Returns:
            object: Query results from fetchall/all.

        Raises:
            AttributeError: If the result has no supported fetch method.
        """
        sql = normalize_non_empty_str(sql, field='sql')
        params = self._normalize_params(params)
        text = self._resolve_text()
        with self.engine.connect() as connection:
            result = connection.execute(text(sql), params)
            fetchall = getattr(result, 'fetchall', None)
            if callable(fetchall):
                return fetchall()
            all_rows = getattr(result, 'all', None)
            if callable(all_rows):
                return all_rows()
        raise AttributeError('sqlalchemy result fetch method not found')

    def execute_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file.

        Args:
            path (str): Path to SQL file.
            params (Mapping[str, object]): Parameter mapping for the SQL file.

        Returns:
            object: Row count if available, otherwise `None`.
        """
        return self.execute_sql(read_sql_file(path), params)

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute a SQL file and fetch results.

        Args:
            path (str): Path to SQL file.
            params (Mapping[str, object]): Parameter mapping for the SQL file.

        Returns:
            object: Query results from fetchall/all.
        """
        return self.fetch_sql(read_sql_file(path), params)


def create_sqlalchemy_executor(
    engine: Any, *, module: Optional[object] = None
) -> SqlAlchemyExecutor:
    """Create a SQLAlchemy-backed SqlExecutor.

    Args:
        engine (Any): Input engine.
        module (Optional[object]): Input module.

    Returns:
        SqlAlchemyExecutor: Computed result.
    """
    return SqlAlchemyExecutor(engine=engine, module=module)

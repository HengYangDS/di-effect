"""SQLAlchemy adapter helpers for di-effect.

Responsibility: Adapt SQLAlchemy adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.markers.injection import Inject
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.runtime.di import di
from di_effect_db.sql import read_sql_file

# ============================================================================
# Dependency Guard
# ============================================================================

_SQLALCHEMY = optional('sqlalchemy')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SqlAlchemyExecutor',
    'SqlAlchemyEngineConfig',
    'SqlAlchemySessionConfig',
    'create_sqlalchemy_engine',
    'create_sqlalchemy_executor',
    'create_sqlalchemy_session_factory',
    'sqlalchemy_executor',
    'sqlalchemy_engine',
    'sqlalchemy_session_factory',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemyEngineConfig:
    """SQLAlchemy engine configuration."""

    url: str
    engine_kwargs: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'engine_kwargs', dict(self.engine_kwargs))


@frozen
class SqlAlchemySessionConfig:
    """SQLAlchemy session factory configuration."""

    session_kwargs: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'session_kwargs', dict(self.session_kwargs))


def create_sqlalchemy_engine(
    url: str,
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a SQLAlchemy engine."""
    url = normalize_non_empty_str(url, field='url')
    driver = module or _SQLALCHEMY.require('sqlalchemy')
    create_engine = getattr(driver, 'create_engine', None)
    if not callable(create_engine):
        raise AttributeError('sqlalchemy create_engine not found')  # noqa: TRY004
    return create_engine(url, **kwargs)


def create_sqlalchemy_session_factory(
    engine: Any,
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a SQLAlchemy session factory."""
    driver = module or _SQLALCHEMY.require('sqlalchemy')
    orm = getattr(driver, 'orm', None)
    if orm is None:
        raise AttributeError('sqlalchemy orm module not found')
    sessionmaker = getattr(orm, 'sessionmaker', None)
    if not callable(sessionmaker):
        raise AttributeError('sqlalchemy sessionmaker not found')  # noqa: TRY004
    return sessionmaker(bind=engine, **kwargs)


@frozen
class SqlAlchemyExecutor:
    """SQL executor backed by a SQLAlchemy engine."""

    engine: Any
    module: Optional[object] = None

    def _resolve_text(self):
        driver = self.module or _SQLALCHEMY.require('sqlalchemy')
        text = getattr(driver, 'text', None)
        if not callable(text):
            raise AttributeError('sqlalchemy text not found')  # noqa: TRY004
        return text

    @staticmethod
    def _normalize_params(params: Optional[Mapping[str, object]]) -> Mapping[str, object]:
        if params is None:
            return {}
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        return dict(params)

    def execute_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
        sql = normalize_non_empty_str(sql, field='sql')
        params = self._normalize_params(params)
        text = self._resolve_text()
        with self.engine.begin() as connection:
            result = connection.execute(text(sql), params)
        return getattr(result, 'rowcount', None)

    def fetch_sql(self, sql: str, params: Optional[Mapping[str, object]] = None) -> object:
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
        return self.execute_sql(read_sql_file(path), params)

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        return self.fetch_sql(read_sql_file(path), params)


def create_sqlalchemy_executor(
    engine: Any, *, module: Optional[object] = None
) -> SqlAlchemyExecutor:
    """Create a SQLAlchemy-backed SqlExecutor."""
    return SqlAlchemyExecutor(engine=engine, module=module)


@di.pure
def sqlalchemy_engine(configuration: Inject[SqlAlchemyEngineConfig]) -> Any:
    """Build a SQLAlchemy engine from configuration."""
    return create_sqlalchemy_engine(configuration.url, **configuration.engine_kwargs)


@di.pure
def sqlalchemy_executor(configuration: Inject[SqlAlchemyEngineConfig]) -> SqlAlchemyExecutor:
    """Build a SQLAlchemy SqlExecutor from configuration."""
    engine = create_sqlalchemy_engine(configuration.url, **configuration.engine_kwargs)
    return create_sqlalchemy_executor(engine)


@di.pure
def sqlalchemy_session_factory(
    configuration: Inject[SqlAlchemyEngineConfig],
    session_configuration: Inject[SqlAlchemySessionConfig],
) -> Any:
    """Build a SQLAlchemy session factory from configuration."""
    engine = create_sqlalchemy_engine(configuration.url, **configuration.engine_kwargs)
    return create_sqlalchemy_session_factory(engine, **session_configuration.session_kwargs)

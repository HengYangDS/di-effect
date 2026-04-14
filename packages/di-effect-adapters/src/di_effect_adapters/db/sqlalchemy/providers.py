"""SQLAlchemy DI providers for di-effect.

Responsibility: Wire DI providers for SQLAlchemy engines and executors.
Usage: Use in dependency injection registries.
Boundary: No direct engine/session creation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import cast

from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.di import di
from di_effect_adapters.db.sqlalchemy.config import SqlAlchemyEngineConfig
from di_effect_adapters.db.sqlalchemy.config import SqlAlchemySessionConfig
from di_effect_adapters.db.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_adapters.db.sqlalchemy.engine import create_sqlalchemy_session_factory
from di_effect_adapters.db.sqlalchemy.executor import SqlAlchemyExecutor
from di_effect_adapters.db.sqlalchemy.executor import create_sqlalchemy_executor

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'sqlalchemy_engine',
    'sqlalchemy_executor',
    'sqlalchemy_session_factory',
]

# ============================================================================
# Public API
# ============================================================================


@di.pure
def sqlalchemy_engine(configuration: Inject[SqlAlchemyEngineConfig]) -> Any:
    """Build a SQLAlchemy engine from configuration.

    Args:
        configuration (Inject[SqlAlchemyEngineConfig]): Injected engine configuration.

    Returns:
        Any: SQLAlchemy engine instance.
    """
    resolved = cast(SqlAlchemyEngineConfig, configuration)
    return create_sqlalchemy_engine(resolved.url, **resolved.engine_kwargs)


@di.pure
def sqlalchemy_executor(configuration: Inject[SqlAlchemyEngineConfig]) -> SqlAlchemyExecutor:
    """Build a SQLAlchemy SqlExecutor from configuration.

    Args:
        configuration (Inject[SqlAlchemyEngineConfig]): Injected engine configuration.

    Returns:
        SqlAlchemyExecutor: SQLAlchemy executor bound to the configured engine.
    """
    resolved = cast(SqlAlchemyEngineConfig, configuration)
    engine = create_sqlalchemy_engine(resolved.url, **resolved.engine_kwargs)
    return create_sqlalchemy_executor(engine)


@di.pure
def sqlalchemy_session_factory(
    configuration: Inject[SqlAlchemyEngineConfig],
    session_configuration: Inject[SqlAlchemySessionConfig],
) -> Any:
    """Build a SQLAlchemy session factory from configuration.

    Args:
        configuration (Inject[SqlAlchemyEngineConfig]): Injected engine configuration.
        session_configuration (Inject[SqlAlchemySessionConfig]): Injected session configuration.

    Returns:
        Any: SQLAlchemy session factory.
    """
    resolved = cast(SqlAlchemyEngineConfig, configuration)
    resolved_session = cast(SqlAlchemySessionConfig, session_configuration)
    engine = create_sqlalchemy_engine(resolved.url, **resolved.engine_kwargs)
    return create_sqlalchemy_session_factory(engine, **resolved_session.session_kwargs)

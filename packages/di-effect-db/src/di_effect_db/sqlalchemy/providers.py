"""SQLAlchemy DI providers for di-effect.

Responsibility: Wire DI providers for SQLAlchemy engines and executors.
Usage: Use in dependency injection registries.
Boundary: No direct engine/session creation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.di import di
from di_effect_db.sqlalchemy.config import SqlAlchemyEngineConfig
from di_effect_db.sqlalchemy.config import SqlAlchemySessionConfig
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_session_factory
from di_effect_db.sqlalchemy.executor import SqlAlchemyExecutor
from di_effect_db.sqlalchemy.executor import create_sqlalchemy_executor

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

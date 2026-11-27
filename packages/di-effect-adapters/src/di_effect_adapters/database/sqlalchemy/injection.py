"""SQLAlchemy dependency-injection surface.

Responsibility: Wire DI providers for SQLAlchemy engines, executors, and sessionmakers.
Usage: Use in dependency-injection registries.
Boundary: No SQLAlchemy runtime dependency-resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import cast

from di_effect_adapters.database.sqlalchemy.engine import SqlAlchemyEngineConfig
from di_effect_adapters.database.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_adapters.database.sqlalchemy.execution import SqlAlchemyExecutor
from di_effect_adapters.database.sqlalchemy.execution import create_sqlalchemy_executor
from di_effect_adapters.database.sqlalchemy.sessionmaker import SqlAlchemySessionmakerConfig
from di_effect_adapters.database.sqlalchemy.sessionmaker import create_sqlalchemy_sessionmaker
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.di import di

# ============================================================================
# Public API
# ============================================================================


@di.pure
def sqlalchemy_engine(configuration: Inject[SqlAlchemyEngineConfig]) -> object:
    """Build a SQLAlchemy engine from configuration."""
    resolved = cast("SqlAlchemyEngineConfig", configuration)
    return create_sqlalchemy_engine(resolved.url, **resolved.create_kwargs)


@di.pure
def sqlalchemy_executor(configuration: Inject[SqlAlchemyEngineConfig]) -> SqlAlchemyExecutor:
    """Build a SQLAlchemy executor from configuration."""
    resolved = cast("SqlAlchemyEngineConfig", configuration)
    engine = create_sqlalchemy_engine(resolved.url, **resolved.create_kwargs)
    return create_sqlalchemy_executor(engine)


@di.pure
def sqlalchemy_sessionmaker(
    configuration: Inject[SqlAlchemyEngineConfig],
    sessionmaker_configuration: Inject[SqlAlchemySessionmakerConfig],
) -> object:
    """Build a SQLAlchemy sessionmaker from configuration."""
    resolved = cast("SqlAlchemyEngineConfig", configuration)
    resolved_sessionmaker = cast("SqlAlchemySessionmakerConfig", sessionmaker_configuration)
    engine = create_sqlalchemy_engine(resolved.url, **resolved.create_kwargs)
    return create_sqlalchemy_sessionmaker(
        engine,
        **resolved_sessionmaker.sessionmaker_kwargs,
    )

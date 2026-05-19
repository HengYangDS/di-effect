"""SQLAlchemy sessionmaker surface.

Responsibility: Model `sessionmaker(...)` config and expose the stable sessionmaker factory.
Usage: Import when constructing SQLAlchemy ORM sessionmakers or injecting their configuration.
Boundary: No engine creation, executor logic, or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sqlalchemy.driver import resolve_sessionmaker
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemySessionmakerConfig:
    """SQLAlchemy sessionmaker configuration."""

    sessionmaker_kwargs: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize sessionmaker configuration fields."""
        object.__setattr__(self, 'sessionmaker_kwargs', dict(self.sessionmaker_kwargs))


def create_sqlalchemy_sessionmaker(
    engine: object,
    *,
    module: object | None = None,
    **kwargs: object,
) -> object:
    """Create a SQLAlchemy sessionmaker bound to one engine."""
    sessionmaker = resolve_sessionmaker(module)
    return sessionmaker(bind=engine, **kwargs)

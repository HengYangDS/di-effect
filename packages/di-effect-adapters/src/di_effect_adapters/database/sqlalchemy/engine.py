"""SQLAlchemy engine surface.

Responsibility: Model engine creation config and expose the stable engine factory.
Usage: Import when constructing SQLAlchemy engines or injecting engine configuration.
Boundary: No executor, sessionmaker, or DI provider logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_adapters.database.sqlalchemy.driver import resolve_create_engine
from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemyEngineConfig:
    """SQLAlchemy engine creation configuration."""

    url: str
    create_kwargs: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize engine configuration fields."""
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'create_kwargs', dict(self.create_kwargs))


def create_sqlalchemy_engine(
    url: str,
    *,
    module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a SQLAlchemy engine."""
    normalized_url = normalize_non_empty_str(url, field='url')
    create_engine = resolve_create_engine(module)
    return create_engine(normalized_url, **kwargs)

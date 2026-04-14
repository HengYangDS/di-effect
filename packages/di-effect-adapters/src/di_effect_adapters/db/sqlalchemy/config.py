"""SQLAlchemy configuration models for di-effect.

Responsibility: Provide normalized config containers for SQLAlchemy helpers.
Usage: Use to validate engine and session factory parameters.
Boundary: No engine/session creation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SqlAlchemyEngineConfig',
    'SqlAlchemySessionConfig',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class SqlAlchemyEngineConfig:
    """SQLAlchemy engine configuration.

    Attributes:
        url (str): SQLAlchemy engine URL.
        engine_kwargs (Mapping[str, object]): Additional keyword arguments for engine creation.
    """

    url: str
    engine_kwargs: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize engine configuration fields."""
        object.__setattr__(self, 'url', normalize_non_empty_str(self.url, field='url'))
        object.__setattr__(self, 'engine_kwargs', dict(self.engine_kwargs))


@frozen
class SqlAlchemySessionConfig:
    """SQLAlchemy session factory configuration.

    Attributes:
        session_kwargs (Mapping[str, object]): Additional keyword arguments for session creation.
    """

    session_kwargs: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize session configuration fields."""
        object.__setattr__(self, 'session_kwargs', dict(self.session_kwargs))

"""SQLAlchemy engine helpers for di-effect.

Responsibility: Create SQLAlchemy engines and session factories.
Usage: Use when wiring SQLAlchemy engine/session dependencies.
Boundary: No executor logic or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_db.sqlalchemy._shared import _SQLALCHEMY

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_sqlalchemy_engine',
    'create_sqlalchemy_session_factory',
]

# ============================================================================
# Public API
# ============================================================================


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
    create_engine = require_callable(create_engine, message='sqlalchemy create_engine not found')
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
    sessionmaker = require_callable(sessionmaker, message='sqlalchemy sessionmaker not found')
    return sessionmaker(bind=engine, **kwargs)

"""SQLAlchemy optional-dependency driver surface.

Responsibility: Resolve SQLAlchemy optional dependency entry points.
Usage: Internal to SQLAlchemy engine, sessionmaker, and execution modules.
Boundary: No engine creation, sessionmaker creation, or DI wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_SQLALCHEMY
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_SQLALCHEMY = adapter_optional_dependency(DEPENDENCY_SQLALCHEMY)

# ============================================================================
# Public API
# ============================================================================


def resolve_sqlalchemy_driver(module: Optional[object]) -> object:
    """Resolve the active SQLAlchemy module."""
    return module or _SQLALCHEMY.require('sqlalchemy')


def resolve_create_engine(module: Optional[object]) -> Callable[..., Any]:
    """Resolve `sqlalchemy.create_engine`."""
    driver = resolve_sqlalchemy_driver(module)
    create_engine = getattr(driver, 'create_engine', None)
    return require_callable(create_engine, message='sqlalchemy create_engine not found')


def resolve_sessionmaker(module: Optional[object]) -> Callable[..., Any]:
    """Resolve `sqlalchemy.orm.sessionmaker`."""
    driver = resolve_sqlalchemy_driver(module)
    orm = getattr(driver, 'orm', None)
    if orm is None:
        raise AttributeError('sqlalchemy orm module not found')
    sessionmaker = getattr(orm, 'sessionmaker', None)
    return require_callable(sessionmaker, message='sqlalchemy sessionmaker not found')


def resolve_text(module: Optional[object]) -> Callable[..., Any]:
    """Resolve `sqlalchemy.text`."""
    driver = resolve_sqlalchemy_driver(module)
    text = getattr(driver, 'text', None)
    return require_callable(text, message='sqlalchemy text not found')

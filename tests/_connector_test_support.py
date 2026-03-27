"""Shared test support for connector integration tests."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.optional.core import optional_available
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool

# ============================================================================
# Helpers
# ============================================================================


def _env_or_default(name: str, default: str) -> str:
    """Read env or default."""
    value = get_env(name, default=None)
    return value if value else default


def _use_real() -> bool:
    """Return use real."""
    return get_env('DI_EFFECT_IT_REAL', default=None) == '1'


def _env_bool(name: str, default: bool = False) -> bool:
    """Read env bool."""
    return get_env_bool(name, default=default)


def _skip_if(name: str, reason: str) -> None:
    """Return skip if."""
    if _env_bool(name, default=False):
        pytest.skip(reason)


def _require_real(option, label: str):
    """Require real."""
    if not optional_available(option):
        raise AssertionError(f'{label} missing while DI_EFFECT_IT_REAL=1')
    return option.require(label)


class _StubConnection:
    def __init__(self, label: str = 'stub') -> None:
        self.label = label
        self.closed = False

    def close(self) -> None:
        self.closed = True

"""Shared helpers for connector integration tests."""

# ============================================================================
# Imports
# ============================================================================

import os

import pytest

from di_effect_core.optional.core import optional_available

# ============================================================================
# Helpers
# ============================================================================


def _env_or_default(name: str, default: str) -> str:
    """Read env or default."""
    value = os.getenv(name)
    return value if value else default


def _use_real() -> bool:
    """Return use real."""
    return os.getenv('DI_EFFECT_IT_REAL') == '1'


def _env_bool(name: str, default: bool = False) -> bool:
    """Read env bool."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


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

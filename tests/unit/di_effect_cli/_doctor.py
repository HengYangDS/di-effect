"""Shared doctor test helpers."""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Test Data
# ============================================================================

ANSI_ESCAPE_RE = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')

# ============================================================================
# Fakes
# ============================================================================


class DummyDistribution:
    """Minimal entry-point distribution metadata stub."""

    def __init__(self, name: str, version: str) -> None:
        self.name = name
        self.version = version


@frozen
class DummyEntryPoint:
    """Minimal importlib entry-point stub for doctor plugin tests."""

    name: str
    _target: object
    value: Optional[str] = None
    dist: Optional[object] = None

    def load(self) -> object:
        if isinstance(self._target, Exception):
            raise self._target
        return self._target


# ============================================================================
# Public API
# ============================================================================


def plain_output(text: str) -> str:
    """Strip ANSI escape sequences from command output."""
    return ANSI_ESCAPE_RE.sub('', text)


class CommandResult:
    """Simple subprocess result stub exposing only ``returncode``."""

    def __init__(self, returncode: int) -> None:
        self.returncode = returncode

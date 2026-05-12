"""Shared doctor test helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.runtime.attrs import frozen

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


class CommandResult:
    """Simple subprocess result stub exposing only ``returncode``."""

    def __init__(self, returncode: int) -> None:
        self.returncode = returncode

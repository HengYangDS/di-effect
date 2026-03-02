"""Optional dependency helpers for compat layer.

Responsibility: Provide lightweight optional imports without core dependencies.
Usage: Use for compat-only dependency probes.
Boundary: Avoid core imports; keep logic minimal.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any
from typing import Optional
from typing import Tuple

from di_effect_compat.metadata import PackageNotFoundError
from di_effect_compat.metadata import metadata

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OptionalDependencyError',
    'optional',
    'optional_available',
]

# ============================================================================
# Types and Constants
# ============================================================================


class OptionalDependencyError(ImportError):
    """Optional dependency missing or incompatible."""


# ============================================================================
# Public API
# ============================================================================


def optional_available(option: Any, override: Optional[bool] = None) -> bool:
    """Return availability for an optional dependency.

    Args:
        option (Any): Optional dependency proxy.
        override (Optional[bool]): Optional explicit availability override.

    Returns:
        bool: True when dependency is available or overridden.
    """
    if override is not None:
        return bool(override)
    return bool(getattr(option, 'available', False))


def optional(
    name: str,
    spec: Optional[str] = None,
    *,
    import_path: Optional[str] = None,
) -> Any:
    """Create a lazy optional dependency proxy.

    Args:
        name (str): Package name to resolve.
        spec (Optional[str]): Optional version specifier string.
        import_path (Optional[str]): Optional import path override.

    Returns:
        Any: Lazy optional dependency proxy.
    """
    return _OptionalProxy(name=name, spec=spec, import_path=import_path or name)


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_spec(spec: Optional[str]) -> Optional[Tuple[str, int]]:
    if not spec:
        return None
    spec = spec.strip()
    if spec.startswith('>='):
        op = '>='
        value = spec[2:]
    elif spec.startswith('<'):
        op = '<'
        value = spec[1:]
    else:
        return None
    try:
        major = int(value.split('.')[0])
    except (TypeError, ValueError):
        return None
    return op, major


def _resolve_version(name: str) -> Optional[str]:
    try:
        value = metadata.version(name)
        if isinstance(value, str):
            return value
        return None
    except PackageNotFoundError:
        return None


def _matches_spec(version: Optional[str], spec: Optional[str]) -> bool:
    if not spec:
        return True
    parsed = _parse_spec(spec)
    if parsed is None:
        return True
    if version is None:
        return False
    try:
        major = int(version.split('.')[0])
    except (TypeError, ValueError):
        return False
    op, required = parsed
    if op == '>=':
        return major >= required
    return major < required


class _OptionalProxy:
    def __init__(self, *, name: str, spec: Optional[str], import_path: str) -> None:
        self._name = name
        self._spec = spec
        self._import_path = import_path
        self._resolved = False
        self._available = False
        self._module: Optional[Any] = None

    @property
    def available(self) -> bool:
        """Return True when the dependency is available."""
        self._resolve()
        return self._available

    def require(self, feature: str) -> Any:
        """Return the resolved module or raise when missing.

        Args:
            feature (str): Feature label for error context.

        Returns:
            Any: Resolved module.

        Raises:
            OptionalDependencyError: When the dependency is unavailable.
        """
        self._resolve()
        if self._available and self._module is not None:
            return self._module
        raise OptionalDependencyError(f'{self._name} is required for {feature}')

    def _resolve(self) -> None:
        if self._resolved:
            return
        self._resolved = True
        try:
            module = importlib.import_module(self._import_path)
        except ImportError:
            self._available = False
            return
        if not _matches_spec(_resolve_version(self._name), self._spec):
            self._available = False
            return
        self._module = module
        self._available = True

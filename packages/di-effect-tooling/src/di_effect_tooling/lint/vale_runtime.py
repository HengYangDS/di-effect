"""Vale runtime discovery helpers.

Responsibility: Resolve Vale CLI across host platforms and local overrides.
Usage: Import `resolve_vale_bin()` / `has_vale()` from script runners.
Boundary: Filesystem and PATH discovery only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Iterable
from typing import Optional

from di_effect_tooling.process.commands import find_executable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'VALE_BIN_ENV',
    'has_vale',
    'resolve_vale_bin',
]

# ============================================================================
# Types and Constants
# ============================================================================

VALE_BIN_ENV = 'DI_EFFECT_VALE_BIN'

_COMMON_VALE_BIN_CANDIDATES = (
    Path('/opt/homebrew/bin/vale'),
    Path('/usr/local/bin/vale'),
    Path('/usr/bin/vale'),
    Path('/snap/bin/vale'),
)

# ============================================================================
# Public API
# ============================================================================


def resolve_vale_bin() -> Optional[Path]:
    """Resolve the Vale executable across overrides, PATH, and platform fallbacks.

    Returns:
        Optional[Path]: Computed result.
    """
    env_override = os.getenv(VALE_BIN_ENV, '').strip()
    if env_override:
        candidate = Path(env_override).expanduser()
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()
        resolved_override = find_executable(env_override)
        if resolved_override:
            return Path(resolved_override).resolve()

    which_path = find_executable('vale')
    if which_path:
        return Path(which_path).resolve()

    for candidate in _iter_platform_candidate_paths():
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()
    return None


def has_vale() -> bool:
    """Return True when Vale can be resolved on this host.

    Returns:
        bool: Computed result.
    """
    return resolve_vale_bin() is not None


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_platform_candidate_paths() -> Iterable[Path]:
    """Yield plausible Vale executable paths across supported host platforms.

    Yields:
        Path: Yielded value.
    """
    for env_key in ('LOCALAPPDATA', 'APPDATA'):
        base = os.getenv(env_key, '').strip()
        if base:
            yield Path(base) / 'Microsoft' / 'WinGet' / 'Links' / 'vale.exe'

    yield Path.home() / 'AppData' / 'Local' / 'Microsoft' / 'WinGet' / 'Links' / 'vale.exe'
    yield Path.home() / 'scoop' / 'shims' / 'vale.exe'

    for candidate in _COMMON_VALE_BIN_CANDIDATES:
        yield candidate

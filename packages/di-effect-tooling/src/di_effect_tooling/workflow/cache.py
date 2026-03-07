"""Workflow cache helper primitives.

Responsibility: Centralize cache env toggles, path resolution, and entry persistence.
Usage: Import in scripts and tooling checks that implement cache fingerprints.
Boundary: Handles cache metadata IO only; does not compute fingerprints.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_cache_entries',
    'resolve_cache_enabled',
    'resolve_cache_path',
    'save_cache_entries',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TRUE_VALUES = frozenset(['1', 'true', 'yes', 'y', 'on'])

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_enabled(*, value: Optional[bool], env_name: str, default: bool = False) -> bool:
    """Resolve cache enablement from CLI and environment values.

    Args:
        value (Optional[bool]): Explicit CLI value.
        env_name (str): Environment variable name for fallback.
        default (bool): Default value when env is unset.

    Returns:
        bool: Resolved cache enablement.
    """
    if value is not None:
        return bool(value)
    raw = os.environ.get(env_name)
    if raw is None:
        return default
    return raw.strip().lower() in _TRUE_VALUES


def resolve_cache_path(
    *,
    root: Path,
    value: Optional[str],
    env_name: str,
    default_path: Path,
) -> Path:
    """Resolve cache file path from CLI override, env override, or default.

    Args:
        root (Path): Repository root.
        value (Optional[str]): Explicit CLI path override.
        env_name (str): Environment variable name for path override.
        default_path (Path): Relative default path under repo root.

    Returns:
        Path: Absolute cache file path.
    """
    if value:
        return Path(value).expanduser().resolve()
    raw = os.environ.get(env_name)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / default_path).resolve()


def load_cache_entries(
    path: Optional[Path], *, expected_version: Optional[int] = None
) -> Dict[str, object]:
    """Load cache entries from a cache payload.

    Args:
        path (Optional[Path]): Cache file path.
        expected_version (Optional[int]): Required payload version.

    Returns:
        Dict[str, object]: Entry mapping from the payload.
    """
    if path is None:
        return {}
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    if not isinstance(payload, dict):
        return {}
    if expected_version is not None and payload.get('version') != int(expected_version):
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def save_cache_entries(
    *,
    path: Optional[Path],
    entries: Dict[str, object],
    version: int,
) -> None:
    """Persist cache entries in the standard payload schema.

    Args:
        path (Optional[Path]): Cache file path.
        entries (Dict[str, object]): Entry mapping to persist.
        version (int): Cache payload schema version.
    """
    if path is None:
        return
    payload = {'version': int(version), 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )

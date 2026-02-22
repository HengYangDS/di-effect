"""Shared text IO helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_text',
    'read_text_optional',
    'write_text',
]

# ============================================================================
# Public API
# ============================================================================


def read_text(path: Path, *, encoding: str = 'utf-8', errors: Optional[str] = None) -> str:
    """Read text from path."""
    if errors is None:
        return path.read_text(encoding=encoding)
    return path.read_text(encoding=encoding, errors=errors)


def read_text_optional(
    path: Path,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    default: str = '',
) -> str:
    """Read text or return default when missing."""
    if not path.exists():
        return default
    return read_text(path, encoding=encoding, errors=errors)


def write_text(
    path: Path,
    content: str,
    *,
    encoding: str = 'utf-8',
    newline: str = '\n',
    ensure_parent: bool = False,
) -> None:
    """Write text to path."""
    if ensure_parent:
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding=encoding, newline=newline) as handle:
        handle.write(content)

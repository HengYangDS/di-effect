"""Text IO helpers.

Responsibility: Read and write text files with consistent defaults.
Usage: Use for small text file IO helpers across scripts and tools.
Boundary: No format parsing or validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_core.constants import DEFAULT_ENCODING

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


def read_text(path: Path, *, encoding: str = DEFAULT_ENCODING, errors: Optional[str] = None) -> str:
    """Read text from path."""
    if errors is None:
        return path.read_text(encoding=encoding)
    return path.read_text(encoding=encoding, errors=errors)


def read_text_optional(
    path: Path,
    *,
    encoding: str = DEFAULT_ENCODING,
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
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    ensure_parent: bool = False,
) -> None:
    """Write text to path."""
    if ensure_parent:
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding=encoding, newline=newline) as handle:
        handle.write(content)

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
from di_effect_stdlib.io._windows_long_path import normalize_windows_long_path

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
    """Read text from path.

    Args:
        path (Path): File path to read.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.

    Returns:
        str: File contents.
    """
    normalized = _normalize_long_path(path)
    if errors is None:
        return normalized.read_text(encoding=encoding)
    return normalized.read_text(encoding=encoding, errors=errors)


def read_text_optional(
    path: Path,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: Optional[str] = None,
    default: str = '',
) -> str:
    """Read text or return default when missing.

    Args:
        path (Path): File path to read.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.
        default (str): Value to return when the file does not exist.

    Returns:
        str: File contents or default value.
    """
    normalized = _normalize_long_path(path)
    if not normalized.exists():
        return default
    return read_text(normalized, encoding=encoding, errors=errors)


def write_text(
    path: Path,
    content: str,
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    ensure_parent: bool = False,
) -> None:
    """Write text to path.

    Args:
        path (Path): File path to write.
        content (str): Text to write.
        encoding (str): Text encoding to use.
        newline (str): Newline to use when writing.
        ensure_parent (bool): Create parent directories when True.
    """
    if ensure_parent:
        path.parent.mkdir(parents=True, exist_ok=True)
    normalized = _normalize_long_path(path)
    with normalized.open('w', encoding=encoding, newline=newline) as handle:
        handle.write(content)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_long_path(path: Path) -> Path:
    return normalize_windows_long_path(path)

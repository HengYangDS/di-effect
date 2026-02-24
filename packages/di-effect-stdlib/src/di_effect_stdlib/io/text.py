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
    """Read text from path.

    Args:
        path (Path): File path to read.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.

    Returns:
        str: File contents.
    """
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
    """Read text or return default when missing.

    Args:
        path (Path): File path to read.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.
        default (str): Value to return when the file does not exist.

    Returns:
        str: File contents or default value.
    """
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
    with path.open('w', encoding=encoding, newline=newline) as handle:
        handle.write(content)

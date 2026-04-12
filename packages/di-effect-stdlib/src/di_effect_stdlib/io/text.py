"""Text IO helpers.

Responsibility: Read and write text files with consistent defaults.
Usage: Use for small text file IO helpers across scripts and tools.
Boundary: No format parsing or validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import IO
from typing import Any
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.io._windows_long_path import normalize_windows_long_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'open_text',
    'read_lines',
    'read_text',
    'read_text_lines',
    'read_text_optional',
    'reject_utf8_bom',
    'write_text',
]

# ============================================================================
# Constants
# ============================================================================

_UTF8_BOM = '\ufeff'
_UTF8_BOM_BYTES = b'\xef\xbb\xbf'

# ============================================================================
# Public API
# ============================================================================


def open_text(
    path: Union[str, Path],
    mode: str = 'r',
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: Optional[str] = None,
    newline: Optional[str] = None,
    ensure_parent: bool = False,
) -> IO[str]:
    """Open a text file with consistent path normalization and defaults.

    Args:
        path (Union[str, Path]): File path to open.
        mode (str): Text file mode.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding/encoding.
        newline (Optional[str]): Newline mode passed to ``Path.open``.
        ensure_parent (bool): Create parent directories when True.

    Returns:
        IO[str]: Open text handle.

    Raises:
        ValueError: If a binary mode is provided.
    """
    normalized_mode = str(mode or '').strip() or 'r'
    if 'b' in normalized_mode:
        raise ValueError('open_text only supports text modes.')
    file_path = Path(path)
    if ensure_parent:
        file_path.parent.mkdir(parents=True, exist_ok=True)
    normalized = _normalize_long_path(file_path)
    kwargs = {'encoding': encoding}
    if errors is not None:
        kwargs['errors'] = errors
    if newline is not None:
        kwargs['newline'] = newline
    handle = cast(IO[str], normalized.open(normalized_mode, **kwargs))
    if _should_guard_utf8_bom(encoding):
        return cast(IO[str], _Utf8BomGuardTextHandle(handle, source=str(file_path)))
    return handle


def read_text(
    source: Any,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: Optional[str] = None,
) -> str:
    """Read text from one filesystem path or readable text resource.

    Args:
        source (Any): File path or readable text resource.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.

    Returns:
        str: Text content.
    """
    if isinstance(source, (str, Path)):
        with open_text(source, encoding=encoding, errors=errors) as handle:
            return handle.read()
    return _read_resource_text(source, encoding=encoding, errors=errors)


def read_lines(
    source: Any,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: Optional[str] = None,
    keepends: bool = False,
) -> List[str]:
    """Read text from path and split it into lines.

    Args:
        source (Any): File path or readable text resource.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.
        keepends (bool): Preserve line endings when True.

    Returns:
        List[str]: File content split into lines.
    """
    return read_text_lines(source, encoding=encoding, errors=errors, keepends=keepends)[1]


def read_text_lines(
    source: Any,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: Optional[str] = None,
    keepends: bool = False,
) -> Tuple[str, List[str]]:
    """Read text from path and return both the content and split lines.

    Args:
        source (Any): File path or readable text resource.
        encoding (str): Text encoding to use.
        errors (Optional[str]): Error handling strategy for decoding.
        keepends (bool): Preserve line endings when True.

    Returns:
        Tuple[str, List[str]]: File content and split line view.
    """
    content = read_text(source, encoding=encoding, errors=errors)
    return content, content.splitlines(keepends)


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


def reject_utf8_bom(
    content: str,
    *,
    encoding: str = DEFAULT_ENCODING,
    source: Optional[object] = None,
) -> str:
    """Reject a leading UTF-8 BOM marker for canonical UTF-8 text.

    Args:
        content (str): Text payload to validate.
        encoding (str): Declared text encoding.
        source (Optional[object]): Optional source label for error reporting.

    Returns:
        str: Original text payload when valid.

    Raises:
        UnicodeDecodeError: If a UTF-8 BOM marker is present.
    """
    if _should_guard_utf8_bom(encoding) and str(content or '').startswith(_UTF8_BOM):
        _raise_utf8_bom_error(source)
    return content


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
    with open_text(
        path,
        mode='w',
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(content)


# ============================================================================
# Private Helpers
# ============================================================================


class _Utf8BomGuardTextHandle:
    """Proxy a text handle while rejecting leading UTF-8 BOM markers."""

    def __init__(self, handle: IO[str], *, source: str):
        self._handle = handle
        self._source = source
        self._validated_input = False

    def __enter__(self) -> '_Utf8BomGuardTextHandle':
        self._handle.__enter__()
        return self

    def __exit__(self, *args: object) -> object:
        return self._handle.__exit__(*args)

    def __iter__(self) -> '_Utf8BomGuardTextHandle':
        return self

    def __next__(self) -> str:
        return self._validate_input_chunk(next(self._handle))

    def read(self, size: int = -1) -> str:
        return self._validate_input_chunk(self._handle.read(size))

    def readline(self, size: int = -1) -> str:
        return self._validate_input_chunk(self._handle.readline(size))

    def readlines(self, hint: int = -1) -> List[str]:
        return self._validate_input_lines(self._handle.readlines(hint))

    def write(self, content: str) -> int:
        self._validate_output_chunk(content)
        return self._handle.write(content)

    def writelines(self, lines: Iterable[str]) -> None:
        buffered = list(lines)
        self._validate_output_lines(buffered)
        self._handle.writelines(buffered)

    def seek(self, offset: int, whence: int = 0) -> int:
        position = self._handle.seek(offset, whence)
        if position == 0:
            self._validated_input = False
        return position

    def __getattr__(self, name: str) -> Any:
        return getattr(self._handle, name)

    def _validate_input_chunk(self, chunk: str) -> str:
        if self._validated_input or not chunk:
            return chunk
        self._validated_input = True
        return reject_utf8_bom(chunk, source=self._source)

    def _validate_input_lines(self, lines: List[str]) -> List[str]:
        if self._validated_input:
            return lines
        for line in lines:
            if not line:
                continue
            self._validated_input = True
            reject_utf8_bom(line, source=self._source)
            break
        return lines

    def _validate_output_chunk(self, content: str) -> None:
        if content and _is_at_file_start(self._handle):
            reject_utf8_bom(content, source=self._source)

    def _validate_output_lines(self, lines: Iterable[str]) -> None:
        if not _is_at_file_start(self._handle):
            return
        for line in lines:
            if not line:
                continue
            reject_utf8_bom(line, source=self._source)
            break


def _normalize_long_path(path: Path) -> Path:
    return normalize_windows_long_path(path)


def _read_resource_text(
    source: Any,
    *,
    encoding: str,
    errors: Optional[str],
) -> str:
    reader = getattr(source, 'read_text', None)
    if errors is None and callable(reader):
        return reject_utf8_bom(
            cast(str, reader(encoding=encoding)), encoding=encoding, source=source
        )
    opener = getattr(source, 'open', None)
    if callable(opener):
        kwargs = {'encoding': encoding}
        if errors is not None:
            kwargs['errors'] = errors
        with opener('r', **kwargs) as handle:
            return reject_utf8_bom(cast(str, handle.read()), encoding=encoding, source=source)
    raise TypeError('read_text source must be a path or readable text resource.')


def _is_at_file_start(handle: IO[str]) -> bool:
    try:
        return int(handle.tell()) == 0
    except (AttributeError, OSError, ValueError):
        return False


def _should_guard_utf8_bom(encoding: str) -> bool:
    normalized = str(encoding or '').strip().lower().replace('_', '-')
    return normalized in {'utf-8', 'utf8'}


def _raise_utf8_bom_error(source: Optional[object]) -> None:
    reason = 'UTF-8 BOM is not allowed'
    if source is not None:
        reason = '{0}: {1}'.format(source, reason)
    raise UnicodeDecodeError('utf-8', _UTF8_BOM_BYTES, 0, len(_UTF8_BOM_BYTES), reason)

"""Text IO helpers.

Responsibility: Read and write text files with consistent defaults.
Usage: Use for small text file IO helpers across scripts and tools.
Boundary: No format parsing or validation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import tempfile
from collections.abc import Iterable
from pathlib import Path
from types import TracebackType
from typing import IO
from typing import Self
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING

# ============================================================================
# Types and Constants
# ============================================================================

_UTF8_BOM = "\ufeff"
_UTF8_BOM_BYTES = b"\xef\xbb\xbf"

# ============================================================================
# Public API
# ============================================================================


def open_text(
    path: str | Path,
    mode: str = "r",
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: str | None = None,
    newline: str | None = None,
    ensure_parent: bool = False,
) -> IO[str]:
    """Open a text file with consistent defaults."""
    normalized_mode = str(mode or "").strip() or "r"
    if "b" in normalized_mode:
        raise ValueError("open_text only supports text modes.")
    file_path = Path(path)
    if ensure_parent:
        file_path.parent.mkdir(parents=True, exist_ok=True)
    handle = cast(
        "IO[str]",
        file_path.open(
            normalized_mode,
            encoding=encoding,
            errors=errors,
            newline=newline,
        ),
    )
    if _should_guard_utf8_bom(encoding):
        return cast("IO[str]", _Utf8BomGuardTextHandle(handle, source=str(file_path)))
    return handle


def read_text(
    source: object,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: str | None = None,
) -> str:
    """Read text from one filesystem path or readable text resource."""
    if isinstance(source, (str, Path)):
        with open_text(source, encoding=encoding, errors=errors) as handle:
            return handle.read()
    return _read_resource_text(source, encoding=encoding, errors=errors)


def read_lines(
    source: object,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: str | None = None,
    keepends: bool = False,
) -> list[str]:
    """Read text from path and split it into lines."""
    return read_text_lines(source, encoding=encoding, errors=errors, keepends=keepends)[1]


def read_text_lines(
    source: object,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: str | None = None,
    keepends: bool = False,
) -> tuple[str, list[str]]:
    """Read text from path and return both the content and split lines."""
    content = read_text(source, encoding=encoding, errors=errors)
    return content, content.splitlines(keepends)


def read_text_optional(
    path: Path,
    *,
    encoding: str = DEFAULT_ENCODING,
    errors: str | None = None,
    default: str = "",
) -> str:
    """Read text or return default when missing."""
    if not path.exists():
        return default
    return read_text(path, encoding=encoding, errors=errors)


def reject_utf8_bom(
    content: str,
    *,
    encoding: str = DEFAULT_ENCODING,
    source: object | None = None,
) -> str:
    """Reject a leading UTF-8 BOM marker for canonical UTF-8 text."""
    if _should_guard_utf8_bom(encoding) and str(content or "").startswith(_UTF8_BOM):
        _raise_utf8_bom_error(source)
    return content


def write_text(
    path: str | Path,
    content: str,
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = "\n",
    ensure_parent: bool = False,
) -> None:
    """Write text to path through a sibling temporary file and replace."""
    reject_utf8_bom(content, encoding=encoding, source=path)
    target = Path(path)
    if ensure_parent:
        target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=f".{target.name}.", suffix=".tmp"
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding=encoding, newline=newline) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.replace(target)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


# ============================================================================
# Private Helpers
# ============================================================================


class _Utf8BomGuardTextHandle:
    """Proxy a text handle while rejecting leading UTF-8 BOM markers."""

    def __init__(self, handle: IO[str], *, source: str) -> None:
        self._handle = handle
        self._source = source
        self._validated_input = False

    def __enter__(self) -> Self:
        self._handle.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        return self._handle.__exit__(exc_type, exc, traceback)

    def __iter__(self) -> _Utf8BomGuardTextHandle:
        return self

    def __next__(self) -> str:
        return self._validate_input_chunk(next(self._handle))

    def read(self, size: int = -1) -> str:
        return self._validate_input_chunk(self._handle.read(size))

    def readline(self, size: int = -1) -> str:
        return self._validate_input_chunk(self._handle.readline(size))

    def readlines(self, hint: int = -1) -> list[str]:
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
        self._validated_input = position != 0
        return position

    def __getattr__(self, name: str) -> object:
        return getattr(self._handle, name)

    def _validate_input_chunk(self, chunk: str) -> str:
        if self._validated_input or not chunk:
            return chunk
        self._validated_input = True
        return reject_utf8_bom(chunk, source=self._source)

    def _validate_input_lines(self, lines: list[str]) -> list[str]:
        for line in lines:
            if line:
                self._validate_input_chunk(line)
                break
        return lines

    def _validate_output_chunk(self, content: str) -> None:
        if content and _is_at_file_start(self._handle):
            reject_utf8_bom(content, source=self._source)

    def _validate_output_lines(self, lines: Iterable[str]) -> None:
        for line in lines:
            if line:
                self._validate_output_chunk(line)
                break


def _read_resource_text(
    source: object,
    *,
    encoding: str,
    errors: str | None,
) -> str:
    reader = getattr(source, "read_text", None)
    if errors is None and callable(reader):
        return reject_utf8_bom(
            cast("str", reader(encoding=encoding)), encoding=encoding, source=source
        )
    opener = getattr(source, "open", None)
    if callable(opener):
        kwargs = {"encoding": encoding}
        if errors is not None:
            kwargs["errors"] = errors
        with opener("r", **kwargs) as handle:
            return reject_utf8_bom(cast("str", handle.read()), encoding=encoding, source=source)
    raise TypeError("read_text source must be a path or readable text resource.")


def _is_at_file_start(handle: IO[str]) -> bool:
    try:
        return int(handle.tell()) == 0
    except AttributeError, OSError, ValueError:
        return False


def _should_guard_utf8_bom(encoding: str) -> bool:
    normalized = str(encoding or "").strip().lower().replace("_", "-")
    return normalized in {"utf-8", "utf8"}


def _raise_utf8_bom_error(source: object | None) -> None:
    reason = "UTF-8 BOM is not allowed"
    if source is not None:
        reason = f"{source}: {reason}"
    raise UnicodeDecodeError("utf-8", _UTF8_BOM_BYTES, 0, len(_UTF8_BOM_BYTES), reason)

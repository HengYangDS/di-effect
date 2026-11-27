"""JSONL file loading helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Iterator
from pathlib import Path
from typing import IO
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _iter_jsonl_document_rows
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _iter_jsonl_mapping_rows
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _jsonl_payloads
from di_effect_stdlib.io.text import open_text

# ============================================================================
# Types and Constants
# ============================================================================

_TAIL_READ_BLOCK_BYTES = 8192

# ============================================================================
# Public API
# ============================================================================


def load_jsonl_documents(
    path: object,
    *,
    encoding: str = "utf-8",
    errors: str | None = None,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    read_lines_fn: Callable[..., object] | None = None,
) -> list[object]:
    """Load one JSONL file into a list of JSON document values."""
    if read_lines_fn is not None:
        return _jsonl_payloads(
            _iter_jsonl_document_rows(
                cast("Iterable[str]", read_lines_fn(path, encoding=encoding, errors=errors)),
                parse_document=parse_json_document_fn,
                skip_invalid=skip_invalid,
            )
        )
    return list(
        iter_jsonl_documents(
            path,
            encoding=encoding,
            errors=errors,
            skip_invalid=skip_invalid,
            parse_json_document_fn=parse_json_document_fn,
        )
    )


def load_jsonl_mappings(
    path: object,
    *,
    encoding: str = "utf-8",
    errors: str | None = None,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    read_lines_fn: Callable[..., object] | None = None,
) -> list[dict[str, object]]:
    """Load one JSONL file into a list of top-level mappings."""
    if read_lines_fn is not None:
        return _jsonl_payloads(
            _iter_jsonl_mapping_rows(
                cast("Iterable[str]", read_lines_fn(path, encoding=encoding, errors=errors)),
                parse_document=parse_json_document_fn,
                skip_invalid=skip_invalid,
            )
        )
    return list(
        iter_jsonl_mappings(
            path,
            encoding=encoding,
            errors=errors,
            skip_invalid=skip_invalid,
            parse_json_document_fn=parse_json_document_fn,
        )
    )


def load_optional_jsonl_mappings(
    path: str | Path,
    *,
    encoding: str = "utf-8",
    errors: str | None = None,
    skip_invalid: bool = False,
    load_jsonl_mappings_fn: Callable[..., list[dict[str, object]]] = load_jsonl_mappings,
) -> list[dict[str, object]]:
    """Load one JSONL mapping file when present, otherwise return an empty list."""
    if not Path(path).is_file():
        return []
    return load_jsonl_mappings_fn(path, encoding=encoding, errors=errors, skip_invalid=skip_invalid)


def iter_jsonl_documents(
    path: object,
    *,
    encoding: str = "utf-8",
    errors: str | None = None,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    open_text_fn: Callable[..., object] = open_text,
) -> Iterator[object]:
    """Yield JSON document values from one JSONL file without materializing all rows first."""
    with cast("IO[str]", open_text_fn(path, encoding=encoding, errors=errors)) as handle:
        for _line_no, payload in _iter_jsonl_document_rows(
            cast("Iterable[str]", handle),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        ):
            yield payload


def iter_jsonl_mappings(
    path: object,
    *,
    encoding: str = "utf-8",
    errors: str | None = None,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    open_text_fn: Callable[..., object] = open_text,
) -> Iterator[dict[str, object]]:
    """Yield top-level JSON object rows from one JSONL file without full-file materialization."""
    with cast("IO[str]", open_text_fn(path, encoding=encoding, errors=errors)) as handle:
        for _line_no, payload in _iter_jsonl_mapping_rows(
            cast("Iterable[str]", handle),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        ):
            yield payload


def tail_jsonl_lines(
    path: str | Path,
    *,
    max_lines: int,
    max_bytes: int | None = None,
    encoding: str = "utf-8",
    errors: str | None = None,
    read_block_bytes: int = _TAIL_READ_BLOCK_BYTES,
) -> list[str]:
    """Return complete recent JSONL lines from the end of a file."""
    if max_lines <= 0:
        return []
    byte_limit = _positive_optional_int(max_bytes)
    if max_bytes is not None and byte_limit is None:
        return []
    file_path = Path(path)
    if not file_path.is_file():
        return []
    chunks, position = _tail_jsonl_chunks(
        file_path,
        max_lines=max_lines,
        byte_limit=byte_limit,
        read_block_bytes=read_block_bytes,
    )
    if not chunks:
        return []
    lines = b"".join(chunks).splitlines()
    if position > 0 and lines:
        lines = lines[1:]
    if len(lines) > max_lines:
        lines = lines[-max_lines:]
    decoded = []
    for line in lines:
        try:
            decoded.append(line.decode(encoding, errors=errors or "strict"))
        except UnicodeDecodeError:
            continue
    return decoded


def tail_jsonl_mappings(
    path: str | Path,
    *,
    max_rows: int,
    max_bytes: int | None = None,
    encoding: str = "utf-8",
    errors: str | None = None,
    skip_invalid: bool = True,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
) -> list[dict[str, object]]:
    """Return recent top-level JSON object rows from the end of one JSONL file."""
    return _jsonl_payloads(
        _iter_jsonl_mapping_rows(
            tail_jsonl_lines(
                path,
                max_lines=max_rows,
                max_bytes=max_bytes,
                encoding=encoding,
                errors=errors,
            ),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _tail_jsonl_chunks(
    file_path: Path,
    *,
    max_lines: int,
    byte_limit: int | None,
    read_block_bytes: int,
) -> tuple[list[bytes], int]:
    chunks: list[bytes] = []
    position = 0
    try:
        with file_path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            position = handle.tell()
            newline_count = 0
            block_size = max(1, int(read_block_bytes))
            bytes_read = 0
            while position > 0 and newline_count <= max_lines:
                remaining_bytes = position if byte_limit is None else byte_limit - bytes_read
                if remaining_bytes <= 0:
                    break
                read_size = min(block_size, position, remaining_bytes)
                position -= read_size
                handle.seek(position)
                chunk = handle.read(read_size)
                chunks.insert(0, chunk)
                bytes_read += len(chunk)
                newline_count += chunk.count(b"\n")
    except OSError:
        return [], 0
    return chunks, position


def _positive_optional_int(value: int | None) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None

"""JSON helpers for tests."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_document_line
from di_effect_stdlib.config.loaders.formats.jsonl.load import (
    load_jsonl_documents as load_jsonl_documents_file,
)
from di_effect_stdlib.config.loaders.formats.jsonl.parse import parse_jsonl_documents
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Public API
# ============================================================================


def parse_json_document_text(text: str) -> object:
    """Parse one JSON document string for tests."""
    return parse_json_document(text)


def parse_json_mapping_text(text: str) -> dict[str, object]:
    """Parse one top-level JSON mapping string for tests."""
    return parse_json_mapping(text)


def parse_jsonl_text(text: str) -> list[object]:
    """Parse one JSONL text blob into rows for tests."""
    return list(parse_jsonl_documents(text))


def render_json_document_text(
    payload: object,
    *,
    indent: int | None = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Callable[[object], object] | None = None,
) -> str:
    """Render one JSON document string for tests with a trailing newline."""
    return (
        dump_json_document(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n'
    )


def render_json_mapping_text(
    payload: dict[str, object],
    *,
    indent: int | None = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Callable[[object], object] | None = None,
) -> str:
    """Render one JSON mapping string for tests with a trailing newline."""
    return (
        dump_json_mapping(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n'
    )


def render_jsonl_documents_text(
    rows: Iterable[object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Callable[[object], object] | None = None,
) -> str:
    """Render one JSONL text blob for tests."""
    return ''.join(
        jsonl_document_line(
            row,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        for row in rows
    )


def write_json_document_file(
    path: str | Path,
    payload: object,
    *,
    indent: int | None = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Callable[[object], object] | None = None,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one JSON document file for tests with a trailing newline."""
    write_json_document(
        path,
        payload,
        indent=indent,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        default=default,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def write_json_mapping_file(
    path: str | Path,
    payload: dict[str, object],
    *,
    indent: int | None = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Callable[[object], object] | None = None,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one top-level JSON mapping file for tests with a trailing newline."""
    write_json_mapping(
        path,
        payload,
        indent=indent,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        default=default,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def write_jsonl_documents_file(
    path: str | Path,
    rows: Iterable[object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Callable[[object], object] | None = None,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one JSONL file for tests from canonical JSONL row rendering."""
    write_text(
        Path(path),
        render_jsonl_documents_text(
            rows,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        ),
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def write_json_text_file(
    path: str | Path,
    text: str,
    *,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one raw JSON text fixture file for tests."""
    write_text(
        Path(path),
        text,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def write_jsonl_text_file(
    path: str | Path,
    text: str,
    *,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one raw JSONL text fixture file for tests."""
    write_text(
        Path(path),
        text,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def load_json_document_file(path: str | Path, *, encoding: str = 'utf-8') -> object:
    """Load one JSON document file for tests."""
    return load_json_document(path, encoding=encoding)


def load_json_mapping_file(path: str | Path, *, encoding: str = 'utf-8') -> dict[str, object]:
    """Load one JSON mapping file for tests."""
    return load_json_mapping(path, encoding=encoding)


def load_jsonl_documents(path: str | Path, *, encoding: str = 'utf-8') -> list[object]:
    """Load one JSONL file into parsed JSON rows for tests."""
    return list(load_jsonl_documents_file(path, encoding=encoding))

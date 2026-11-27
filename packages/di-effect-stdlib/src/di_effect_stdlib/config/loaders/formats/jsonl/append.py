"""JSONL file append helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_document_line
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_mapping_line
from di_effect_stdlib.io.text import open_text

# ============================================================================
# Public API
# ============================================================================


def append_jsonl_document(
    path: str | Path,
    payload: object,
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Callable[[object], object] | None = None,
    encoding: str = DEFAULT_ENCODING,
    ensure_parent: bool = False,
    jsonl_document_line_fn: Callable[..., str] | None = None,
) -> None:
    """Append one JSON document row to a JSONL file."""
    render_row = jsonl_document_line if jsonl_document_line_fn is None else jsonl_document_line_fn
    _append_jsonl_row(
        path,
        render_row(
            payload,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        ),
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def append_jsonl_mapping(
    path: str | Path,
    payload: Mapping[str, object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Callable[[object], object] | None = None,
    encoding: str = DEFAULT_ENCODING,
    ensure_parent: bool = False,
    jsonl_mapping_line_fn: Callable[..., str] | None = None,
) -> None:
    """Append one top-level mapping row to a JSONL file."""
    render_row = jsonl_mapping_line if jsonl_mapping_line_fn is None else jsonl_mapping_line_fn
    _append_jsonl_row(
        path,
        render_row(
            payload,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        ),
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _append_jsonl_row(
    path: str | Path,
    row: str,
    *,
    encoding: str,
    ensure_parent: bool,
) -> None:
    """Append one already-rendered JSONL row."""
    with open_text(
        path,
        mode="a",
        encoding=encoding,
        newline="\n",
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(row)

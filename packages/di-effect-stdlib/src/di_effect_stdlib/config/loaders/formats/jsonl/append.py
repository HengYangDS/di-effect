"""JSONL file append helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_document_line
from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_mapping_line
from di_effect_stdlib.io.text import open_text

# ============================================================================
# Public API
# ============================================================================


def append_jsonl_document(
    path: Union[str, Path],
    payload: object,
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[object], object]] = None,
    encoding: str = DEFAULT_ENCODING,
    ensure_parent: bool = False,
    jsonl_document_line_fn: Optional[Callable[..., str]] = None,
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
    path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[object], object]] = None,
    encoding: str = DEFAULT_ENCODING,
    ensure_parent: bool = False,
    jsonl_mapping_line_fn: Optional[Callable[..., str]] = None,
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
    path: Union[str, Path],
    row: str,
    *,
    encoding: str,
    ensure_parent: bool,
) -> None:
    """Append one already-rendered JSONL row."""
    with open_text(
        path,
        mode='a',
        encoding=encoding,
        newline='\n',
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(row)

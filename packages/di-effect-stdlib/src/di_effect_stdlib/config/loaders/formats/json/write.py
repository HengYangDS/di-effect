"""JSON file writing helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Public API
# ============================================================================


def write_json_document(  # noqa: PLR0913
    path: str | Path,
    payload: object,
    *,
    indent: int | None = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Callable[[object], object] | None = None,
    encoding: str = DEFAULT_ENCODING,
    newline: str = "\n",
    mode: str = "w",
    ensure_parent: bool = False,
    dump_json_document_fn: Callable[..., str] | None = None,
) -> None:
    """Write one JSON document with a trailing newline."""
    render_document = dump_json_document if dump_json_document_fn is None else dump_json_document_fn
    text = (
        render_document(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + "\n"
    )
    if mode in ("w", ""):
        write_text(path, text, encoding=encoding, newline=newline, ensure_parent=ensure_parent)
        return
    with open_text(
        path,
        mode=mode,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(text)


def write_json_mapping(  # noqa: PLR0913
    path: str | Path,
    payload: Mapping[str, object],
    *,
    indent: int | None = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Callable[[object], object] | None = None,
    encoding: str = DEFAULT_ENCODING,
    newline: str = "\n",
    mode: str = "w",
    ensure_parent: bool = False,
    dump_json_mapping_fn: Callable[..., str] | None = None,
) -> None:
    """Write one top-level JSON mapping with a trailing newline."""
    render_mapping = dump_json_mapping if dump_json_mapping_fn is None else dump_json_mapping_fn
    text = (
        render_mapping(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + "\n"
    )
    if mode in ("w", ""):
        write_text(path, text, encoding=encoding, newline=newline, ensure_parent=ensure_parent)
        return
    with open_text(
        path,
        mode=mode,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(text)

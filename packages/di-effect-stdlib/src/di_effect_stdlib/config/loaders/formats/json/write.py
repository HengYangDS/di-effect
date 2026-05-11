"""JSON file writing helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.io.text import open_text

# ============================================================================
# Public API
# ============================================================================


def write_json_document(  # noqa: PLR0913
    path: Union[str, Path],
    payload: object,
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[object], object]] = None,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
    dump_json_document_fn: Optional[Callable[..., str]] = None,
) -> None:
    """Write one JSON document with a trailing newline."""
    render_document = dump_json_document if dump_json_document_fn is None else dump_json_document_fn
    with open_text(
        path,
        mode=mode,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(
            render_document(
                payload,
                indent=indent,
                ensure_ascii=ensure_ascii,
                sort_keys=sort_keys,
                default=default,
            )
            + '\n'
        )


def write_json_mapping(  # noqa: PLR0913
    path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[object], object]] = None,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
    dump_json_mapping_fn: Optional[Callable[..., str]] = None,
) -> None:
    """Write one top-level JSON mapping with a trailing newline."""
    render_mapping = dump_json_mapping if dump_json_mapping_fn is None else dump_json_mapping_fn
    with open_text(
        path,
        mode=mode,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    ) as handle:
        handle.write(
            render_mapping(
                payload,
                indent=indent,
                ensure_ascii=ensure_ascii,
                sort_keys=sort_keys,
                default=default,
            )
            + '\n'
        )

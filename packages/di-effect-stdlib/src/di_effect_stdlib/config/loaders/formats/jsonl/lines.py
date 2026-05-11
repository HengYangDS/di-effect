"""JSONL line rendering helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping

# ============================================================================
# Public API
# ============================================================================


def jsonl_document_line(
    payload: object,
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[object], object]] = None,
    dump_json_document_fn: Callable[..., str] = dump_json_document,
) -> str:
    """Return one compact JSONL document line with a trailing newline."""
    return (
        dump_json_document_fn(
            payload,
            indent=None,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n'
    )


def jsonl_mapping_line(
    payload: Mapping[str, object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[object], object]] = None,
    dump_json_mapping_fn: Callable[..., str] = dump_json_mapping,
) -> str:
    """Return one compact JSONL mapping line with a trailing newline."""
    return (
        dump_json_mapping_fn(
            payload,
            indent=None,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n'
    )

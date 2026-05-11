"""JSONL file loading helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Union
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _iter_jsonl_document_rows
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _iter_jsonl_mapping_rows
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _jsonl_payloads
from di_effect_stdlib.io.text import read_lines

# ============================================================================
# Public API
# ============================================================================


def load_jsonl_documents(
    path: object,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    read_lines_fn: Callable[..., object] = read_lines,
) -> List[object]:
    """Load one JSONL file into a list of JSON document values."""
    return _jsonl_payloads(
        _iter_jsonl_document_rows(
            cast(Iterable[str], read_lines_fn(path, encoding=encoding, errors=errors)),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        )
    )


def load_jsonl_mappings(
    path: object,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    read_lines_fn: Callable[..., object] = read_lines,
) -> List[Dict[str, object]]:
    """Load one JSONL file into a list of top-level mappings."""
    return _jsonl_payloads(
        _iter_jsonl_mapping_rows(
            cast(Iterable[str], read_lines_fn(path, encoding=encoding, errors=errors)),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        )
    )


def load_optional_jsonl_mappings(
    path: Union[str, Path],
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    skip_invalid: bool = False,
    load_jsonl_mappings_fn: Callable[..., List[Dict[str, object]]] = load_jsonl_mappings,
) -> List[Dict[str, object]]:
    """Load one JSONL mapping file when present, otherwise return an empty list."""
    if not Path(path).is_file():
        return []
    return load_jsonl_mappings_fn(path, encoding=encoding, errors=errors, skip_invalid=skip_invalid)

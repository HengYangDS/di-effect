"""JSON file loading helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Union

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.io.text import read_text as read_text_path

# ============================================================================
# Public API
# ============================================================================


def load_json_document(
    path: object,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
    read_text_fn: Callable[..., str] = read_text_path,
) -> object:
    """Load one JSON file into one JSON document value."""
    return parse_json_document_fn(read_text_fn(path, encoding=encoding, errors=errors))


def load_json_mapping(
    path: object,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    load_json_document_fn: Callable[..., object] = load_json_document,
) -> Dict[str, object]:
    """Load one JSON file into a top-level mapping."""
    data = load_json_document_fn(path, encoding=encoding, errors=errors)
    if not isinstance(data, MappingABC):
        raise TypeError('JSON documents must parse to a top-level object.')
    return {str(key): value for key, value in data.items()}


def load_optional_json_mapping(
    path: Union[str, Path],
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    load_json_mapping_fn: Callable[..., Dict[str, object]] = load_json_mapping,
) -> Dict[str, object]:
    """Load one JSON mapping file when present, otherwise return an empty mapping."""
    if not Path(path).is_file():
        return {}
    return load_json_mapping_fn(path, encoding=encoding, errors=errors)

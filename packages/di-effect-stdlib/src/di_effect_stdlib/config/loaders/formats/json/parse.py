"""JSON parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Callable
from collections.abc import Mapping as MappingABC

# ============================================================================
# Public API
# ============================================================================


def parse_json_document(content: str) -> object:
    """Parse JSON text into one JSON document value."""
    return json.loads(content)


def parse_json_mapping(
    content: str,
    *,
    parse_json_document_fn: Callable[[str], object] = parse_json_document,
) -> dict[str, object]:
    """Parse JSON text into one top-level mapping."""
    data = parse_json_document_fn(content)
    if not isinstance(data, MappingABC):
        raise TypeError("JSON documents must parse to a top-level object.")
    return {str(key): value for key, value in data.items()}

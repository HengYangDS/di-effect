"""JSONL parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import List

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _iter_jsonl_document_rows
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _iter_jsonl_mapping_rows
from di_effect_stdlib.config.loaders.formats.jsonl._rows import _jsonl_payloads

# ============================================================================
# Public API
# ============================================================================


def parse_jsonl_documents(
    content: str,
    *,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], Any] = parse_json_document,
) -> List[Any]:
    """Parse JSONL text into a list of JSON document values."""
    return _jsonl_payloads(
        _iter_jsonl_document_rows(
            content.splitlines(),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        )
    )


def parse_jsonl_mappings(
    content: str,
    *,
    skip_invalid: bool = False,
    parse_json_document_fn: Callable[[str], Any] = parse_json_document,
) -> List[Dict[str, Any]]:
    """Parse JSONL text into a list of top-level mappings."""
    return _jsonl_payloads(
        _iter_jsonl_mapping_rows(
            content.splitlines(),
            parse_document=parse_json_document_fn,
            skip_invalid=skip_invalid,
        )
    )

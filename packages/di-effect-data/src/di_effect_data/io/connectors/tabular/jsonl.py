"""Tabular JSONL helpers shared across IO connectors.

Responsibility: Encode mapping rows into JSONL bytes or files.
Usage: Import when a connector needs JSONL serialization for tabular rows.
Boundary: No backend execution, metadata parsing, or row-shape validation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_mapping_line
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Public API
# ============================================================================


def write_jsonl(path: Path, rows: Iterable[Mapping[str, object]], *, encoding: str) -> None:
    """Write rows to a JSONL file."""
    write_text(path, _render_jsonl(rows), encoding=encoding, newline="\n")


def encode_jsonl(rows: Iterable[Mapping[str, object]], *, encoding: str) -> bytes:
    """Encode rows into JSONL bytes."""
    return _render_jsonl(rows).encode(encoding)


# ============================================================================
# Private Helpers
# ============================================================================


def _render_jsonl(rows: Iterable[Mapping[str, object]]) -> str:
    """Render rows into canonical JSONL text without a trailing newline."""
    return "".join(jsonl_mapping_line(row) for row in rows).rstrip("\n")

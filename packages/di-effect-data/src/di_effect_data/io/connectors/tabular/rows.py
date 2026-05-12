"""Tabular row helpers shared across IO connectors.

Responsibility: Normalize row-like payloads and expose row-count/coercion helpers.
Usage: Import when a connector reads or writes mapping-based row sequences.
Boundary: No metadata parsing, file IO, or backend execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def normalize_rows(rows: object) -> object:
    """Normalize row containers into mapping-like payloads when possible."""
    if not isinstance(rows, (list, tuple)):
        return rows
    normalized = []
    for row in rows:
        if hasattr(row, '_mapping'):
            row_mapping = cast(Mapping[object, object], row._mapping)
            normalized.append({str(key): value for key, value in row_mapping.items()})
        elif isinstance(row, MappingABC):
            row_mapping = cast(Mapping[object, object], row)
            normalized.append({str(key): value for key, value in row_mapping.items()})
        else:
            normalized.append(row)
    return normalized


def count_rows(data: object) -> Optional[int]:
    """Return a row count for sequence-like data."""
    if isinstance(data, (list, tuple)):
        return len(data)
    return None


def mapping_rows(rows: object) -> Optional[Sequence[Mapping[str, object]]]:
    """Return rows when the payload is a sequence of mappings."""
    if isinstance(rows, (list, tuple)) and (not rows or isinstance(rows[0], MappingABC)):
        normalized = []
        for row in rows:
            if isinstance(row, MappingABC):
                row_mapping = cast(Mapping[object, object], row)
                normalized.append({str(key): value for key, value in row_mapping.items()})
        return normalized
    return None


def coerce_row_payload(rows: object) -> Tuple[Sequence[Mapping[str, object]], Optional[int]]:
    """Coerce row payload into a sequence of mappings."""
    row_list = mapping_rows(rows)
    if row_list is not None:
        return row_list, len(row_list)
    raise TypeError('rdbms sink expects a list of mappings')

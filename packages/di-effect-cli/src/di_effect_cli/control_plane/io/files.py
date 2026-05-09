"""Control-plane file list helpers.

Responsibility: Normalize and merge control-plane task file lists.
Usage: Use normalize_files/normalize_file_entry to canonicalize file inputs.
Boundary: String-only normalization; no filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_core.normalize.tokens.sequences.text import text_values

# ============================================================================
# Public API
# ============================================================================


def normalize_files(value: object) -> List[str]:
    """Normalize a comma-delimited or list input into file paths."""
    if not value:
        return []
    items = text_values(value, split_commas=True)
    normalized: List[str] = []
    for item in items:
        entry = normalize_file_entry(item)
        if entry:
            normalized.append(entry)
    return normalized


def normalize_file_entry(value: object) -> str:
    """Normalize a single file entry for control-plane tracking."""
    return str(value).strip().replace('\\', '/')


def merge_files(*values: List[str]) -> List[str]:
    """Merge file lists while preserving order and uniqueness."""
    merged: List[str] = []
    seen = set()
    for items in values:
        for item in items:
            if not item:
                continue
            if item in seen:
                continue
            seen.add(item)
            merged.append(item)
    return merged

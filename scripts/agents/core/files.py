"""ACP-2 file list helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_merge_files',
    '_normalize_file_entry',
    '_normalize_files',
]

# ============================================================================
# Helpers
# ============================================================================


def _normalize_files(value) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [_normalize_file_entry(item) for item in value if _normalize_file_entry(item)]
    text = str(value)
    return [_normalize_file_entry(item) for item in text.split(',') if _normalize_file_entry(item)]


def _normalize_file_entry(value) -> str:
    return str(value).strip().replace('\\', '/')


def _merge_files(*values: List[str]) -> List[str]:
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

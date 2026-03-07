"""Collection helpers for workflow scripts.

Responsibility: Provide reusable collection transforms used by orchestration scripts.
Usage: Reuse in maintenance/run scripts to avoid duplicating list normalization logic.
Boundary: Pure in-memory transforms only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'dedupe_preserve_order',
    'normalize_and_dedupe_strings',
]

# ============================================================================
# Public API
# ============================================================================


def dedupe_preserve_order(items: Sequence[str]) -> List[str]:
    """Deduplicate string items while preserving first-seen order.

    Args:
        items (Sequence[str]): Input values.

    Returns:
        List[str]: Deduplicated values in original order.
    """
    return list(dict.fromkeys(items))


def normalize_and_dedupe_strings(
    items: Sequence[object],
    *,
    strip: bool = True,
    drop_empty: bool = True,
) -> List[str]:
    """Normalize values to strings and de-duplicate with stable order.

    Args:
        items (Sequence[object]): Raw values.
        strip (bool): Whether to trim surrounding whitespace.
        drop_empty (bool): Whether to omit empty strings after normalization.

    Returns:
        List[str]: Normalized and de-duplicated values.
    """
    normalized: List[str] = []
    for raw in items:
        value = str(raw)
        if strip:
            value = value.strip()
        if drop_empty and not value:
            continue
        normalized.append(value)
    return dedupe_preserve_order(normalized)

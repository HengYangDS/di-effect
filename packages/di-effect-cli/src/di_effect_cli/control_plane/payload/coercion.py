"""Control-plane dynamic payload normalization.

Responsibility: provide typed projections for list/dict fields crossing dynamic runtime views.
Usage: import before reading optional payload fields from snapshot, awareness, gate, or task data.
Boundary: no validation or business policy; callers decide required shape and semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

# ============================================================================
# Public API
# ============================================================================


def object_dict(value: object) -> Dict[str, object]:
    """Return a plain string-keyed dict for dynamic payload fields."""
    if not isinstance(value, dict):
        return {}
    return {str(key): item for key, item in value.items()}


def object_list(value: object) -> List[object]:
    """Return a plain list for dynamic payload fields."""
    if not isinstance(value, list):
        return []
    return list(value)


def object_record_map(value: object) -> Dict[str, Dict[str, object]]:
    """Return a string-keyed mapping whose values are plain dynamic record dicts."""
    if not isinstance(value, dict):
        return {}
    records: Dict[str, Dict[str, object]] = {}
    for key, item in value.items():
        if isinstance(item, dict):
            records[str(key)] = object_dict(item)
    return records

"""Provider payload helpers for work-tracking task adapters.

Responsibility: Normalize weakly typed provider payload fragments into stable scalar and row shapes.
Usage: Import from provider clients, adapters, and tag/label kernels that parse API payloads.
Boundary: Pure payload coercion only; no HTTP transport, environment loading, or task rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def coerce_dict_items(raw: object) -> List[Dict[str, object]]:
    """Normalize one list payload into dictionary rows only."""
    if not isinstance(raw, list):
        return []
    rows: List[Dict[str, object]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        rows.append(cast(Dict[str, object], item))
    return rows


def payload_responsible_agent_id(payload: object) -> str:
    """Resolve the canonical payload responsible-agent id."""
    return str(getattr(payload, 'responsible_agent_id', None) or '').strip()


def safe_positive_int(raw: object, *, default: int) -> int:
    """Parse positive int with fallback."""
    try:
        value = int(str(raw or '').strip())
    except ValueError:
        return default
    if value < 1:
        return default
    return value

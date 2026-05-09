"""Mapping payload coercion for projection inputs.

Responsibility: copy mapping-like payloads into stable JSON-friendly mapping rows.
Usage: import when normalizing untrusted read-model rows before semantic projection.
Boundary: no field declaration, projection execution, domain semantics, IO, or mutation policy.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import List
from typing import Mapping
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def mapping_payload(value: object) -> Dict[str, object]:
    """Return one copied mapping payload, or ``{}`` for non-mapping input."""
    if not isinstance(value, MappingABC):
        return {}
    value_mapping = cast(Mapping[object, object], value)
    return {str(key): item for key, item in value_mapping.items()}


def mapping_list(values: object) -> List[Dict[str, object]]:
    """Return copied mapping rows from one concrete list-or-tuple payload."""
    if not isinstance(values, (list, tuple)):
        return []
    return [mapping_payload(item) for item in values if isinstance(item, Mapping)]

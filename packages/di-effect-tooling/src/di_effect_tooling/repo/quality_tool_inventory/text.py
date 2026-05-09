"""Quality inventory text-normalization helpers.

Responsibility: normalize scalar strings and table-safe text fragments for inventory code.
Usage: import from quality-tool inventory modules that need text cleanup only.
Boundary: pure text normalization only; no filesystem or process mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def safe_string(value: object) -> str:
    """Return one trimmed string token."""
    if not isinstance(value, str):
        return ''
    return value.strip()


def object_dict(value: object) -> Dict[str, object]:
    """Return one mapping payload when possible."""
    return cast(Dict[str, object], value) if isinstance(value, dict) else {}


def mapping_rows(value: object) -> List[Dict[str, object]]:
    """Return mapping rows from one weakly-typed list payload."""
    return (
        [cast(Dict[str, object], item) for item in value if isinstance(item, dict)]
        if isinstance(value, (list, tuple))
        else []
    )


def string_list(value: object) -> List[str]:
    """Return ordered non-empty string items."""
    if not isinstance(value, (list, tuple)):
        return []
    items: List[str] = []
    for item in value:
        token = safe_string(item)
        if token:
            items.append(token)
    return items


def string_set(value: object) -> Set[str]:
    """Return unique non-empty string items from a generic container."""
    return (
        {token for item in value for token in (safe_string(item),) if token}
        if isinstance(value, (list, tuple, set, frozenset))
        else set()
    )


def sorted_unique_strings(values: Iterable[object]) -> List[str]:
    """Return sorted unique normalized strings."""
    return sorted({token for value in values for token in (safe_string(value),) if token})


def yes_no(value: object) -> str:
    """Render one truthy value as a stable yes/no token."""
    return 'yes' if bool(value) else 'no'


def table_cell(value: str) -> str:
    """Escape one Markdown table cell."""
    return value.replace('|', '\\|')

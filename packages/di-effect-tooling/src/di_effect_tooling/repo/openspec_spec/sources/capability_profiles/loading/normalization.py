"""OpenSpec capability-profile value normalization."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def required_string(value: object, *, label: str) -> str:
    """Return one required non-blank string value."""
    if not isinstance(value, str):
        raise TypeError(f'OpenSpec capability profile {label} must be a string')
    text = value.strip()
    if not text:
        raise ValueError(f'OpenSpec capability profile {label} must not be blank')
    return text


def string_tuple(value: object, *, label: str) -> Tuple[str, ...]:
    """Normalize one list of strings into ordered unique tuple form."""
    if not isinstance(value, list):
        raise TypeError(f'OpenSpec capability profile {label} must be a list')
    ordered: List[str] = []
    seen: Set[str] = set()
    for raw_item in value:
        if not isinstance(raw_item, str):
            raise TypeError(f'OpenSpec capability profile {label} items must be strings')
        item = raw_item.strip()
        if not item or item in seen:
            continue
        ordered.append(item)
        seen.add(item)
    return tuple(ordered)


def facet_mapping(value: object, *, label: str) -> Dict[str, Tuple[str, ...]]:
    """Normalize recommended facet mapping to `axis -> values`."""
    if not isinstance(value, dict):
        raise TypeError(f'OpenSpec capability profile {label} must be a TOML table')
    mapping: Dict[str, Tuple[str, ...]] = {}
    for raw_axis, raw_values in value.items():
        if not isinstance(raw_axis, str):
            raise TypeError(f'OpenSpec capability profile {label} keys must be strings')
        axis = raw_axis.strip().lower()
        if not axis:
            raise ValueError(f'OpenSpec capability profile {label} axis names must not be blank')
        mapping[axis] = string_tuple(raw_values, label=f'{label}.{axis}')
    return mapping

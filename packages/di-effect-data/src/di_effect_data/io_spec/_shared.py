"""Shared IO spec helpers.

Responsibility: Provide shared helper functions for IO spec builders.
Usage: Internal to di_effect_data.io_spec submodules.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _merge_params(
    params: Optional[Mapping[str, object]],
    **extras: Optional[object],
) -> Optional[Dict[str, object]]:
    """Merge parameter mappings with optional extra fields.

    Args:
        params (Optional[Mapping[str, object]]): Base parameter mapping.
        **extras (Optional[object]): Extra parameter values to merge when non-None.

    Returns:
        Optional[Dict[str, object]]: Merged parameter mapping, or None when empty.
    """
    merged: Dict[str, object] = dict(params or {})
    for key, value in extras.items():
        if value is not None:
            merged[key] = value
    return merged or None


def _file_spec(
    prefix: str,
    *,
    path: str,
    fmt: str,
    params: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    """Build a file-backed IO spec payload.

    Args:
        prefix (str): Metadata prefix such as ``source`` or ``sink``.
        path (str): File path.
        fmt (str): File format token.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: File-backed IO spec payload.
    """
    payload: Dict[str, object] = {
        f'{prefix}.type': 'file',
        f'{prefix}.path': normalize_non_empty_str(path, field=f'{prefix}.path'),
        f'{prefix}.format': normalize_non_empty_str(fmt, field=f'{prefix}.format', lower=True),
    }
    merged = _merge_params(params)
    if merged:
        payload[f'{prefix}.params'] = merged
    return payload


def _object_spec(
    store: str,
    prefix: str,
    *,
    uri: str,
    fmt: str,
    params: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    """Build an object-store IO spec payload.

    Args:
        store (str): Object-store type token.
        prefix (str): Metadata prefix such as ``source`` or ``sink``.
        uri (str): Object-store URI.
        fmt (str): Object format token.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Object-store IO spec payload.
    """
    payload: Dict[str, object] = {
        f'{prefix}.type': normalize_non_empty_str(store, field=f'{prefix}.type', lower=True),
        f'{prefix}.uri': normalize_non_empty_str(uri, field=f'{prefix}.uri'),
        f'{prefix}.format': normalize_non_empty_str(fmt, field=f'{prefix}.format', lower=True),
    }
    merged = _merge_params(params)
    if merged:
        payload[f'{prefix}.params'] = merged
    return payload

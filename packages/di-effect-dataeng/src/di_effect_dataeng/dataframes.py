"""Dataframe conversion helpers.

Responsibility: Convert between DataAsset records and dataframe formats.
Usage: Use when bridging pipelines with dataframe APIs.
Boundary: Does not run dataframe engines.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_dataeng.assets import DataAsset
from di_effect_dataframe.frames import create_arrow_table
from di_effect_dataframe.frames import create_polars_frame

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'asset_to_arrow_table',
    'asset_to_polars',
]

# ============================================================================
# Public API
# ============================================================================


def asset_to_polars(
    asset: Any,
    *,
    schema: Optional[Any] = None,
    polars_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Polars DataFrame from an asset or raw data."""
    payload = _asset_payload(asset)
    return create_polars_frame(payload, schema=schema, polars_module=polars_module, **kwargs)


def asset_to_arrow_table(asset: Any, *, arrow_module: Optional[object] = None) -> Any:
    """Create a PyArrow Table from an asset or mapping."""
    payload = _asset_payload(asset)
    if not isinstance(payload, Mapping):
        raise TypeError('asset data must be a mapping for arrow tables')
    return create_arrow_table(payload, arrow_module=arrow_module)


# ============================================================================
# Private Helpers
# ============================================================================


def _asset_payload(asset: Any) -> Any:
    """Internal helper for asset payload."""
    if isinstance(asset, DataAsset):
        return asset.data
    return asset

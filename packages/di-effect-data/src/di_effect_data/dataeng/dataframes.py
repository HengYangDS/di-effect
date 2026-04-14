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

from di_effect_data.dataeng.assets import DataAsset
from di_effect_data.dataframe.frames import create_arrow_table
from di_effect_data.dataframe.frames import create_polars_frame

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
    """Create a Polars DataFrame from an asset or raw data.

    Args:
        asset (Any): Asset or raw payload to convert.
        schema (Optional[Any]): Optional schema forwarded to Polars.
        polars_module (Optional[object]): Optional Polars module override.
        **kwargs (Any): Additional keyword arguments forwarded to frame creation.

    Returns:
        Any: Polars dataframe-like object.
    """
    payload = _asset_payload(asset)
    return create_polars_frame(payload, schema=schema, polars_module=polars_module, **kwargs)


def asset_to_arrow_table(asset: Any, *, arrow_module: Optional[object] = None) -> Any:
    """Create a PyArrow Table from an asset or mapping.

    Args:
        asset (Any): Asset or raw payload to convert.
        arrow_module (Optional[object]): Optional PyArrow module override.

    Returns:
        Any: PyArrow table-like object.

    Raises:
        TypeError: If the resolved asset payload is not a mapping.
    """
    payload = _asset_payload(asset)
    if not isinstance(payload, Mapping):
        raise TypeError('asset data must be a mapping for arrow tables')
    return create_arrow_table(payload, arrow_module=arrow_module)


# ============================================================================
# Private Helpers
# ============================================================================


def _asset_payload(asset: Any) -> Any:
    """Build asset payload.

    Args:
        asset (Any): Asset or raw payload candidate.

    Returns:
        Any: Extracted asset payload.
    """
    if isinstance(asset, DataAsset):
        return asset.data
    return asset

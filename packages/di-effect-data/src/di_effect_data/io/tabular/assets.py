"""Tabular asset payload helpers.

Responsibility: Normalize tabular asset-like inputs into raw payloads.
Usage: Import from frame adapters that accept `DataAsset` or raw values.
Boundary: Payload extraction only; no runtime or IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.artifacts.data_asset import DataAsset

# ============================================================================
# Public API
# ============================================================================


def asset_payload(asset: object) -> object:
    """Return the wrapped payload for a data asset or raw value."""
    if isinstance(asset, DataAsset):
        return asset.data
    return asset

"""Tests for memmap metadata key contracts."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.memmap.spec.metadata import MEMMAP_DTYPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_FILES_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_LAYOUT_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_MANIFEST_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_MODE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_OFFSET_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_ORDER_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHAPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHARD_ROWS_KEY
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY

# ============================================================================
# Tests
# ============================================================================


def test_memmap_metadata_keys_are_registered() -> None:
    keys = (
        MEMMAP_DTYPE_KEY,
        MEMMAP_FILES_KEY,
        MEMMAP_LAYOUT_KEY,
        MEMMAP_MANIFEST_KEY,
        MEMMAP_MODE_KEY,
        MEMMAP_OFFSET_KEY,
        MEMMAP_ORDER_KEY,
        MEMMAP_SHAPE_KEY,
        MEMMAP_SHARD_ROWS_KEY,
    )

    missing = sorted(key for key in keys if DEFAULT_METADATA_REGISTRY.get_key(key) is None)

    assert missing == []

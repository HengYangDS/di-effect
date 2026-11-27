"""Memmap metadata key contract.

Responsibility: Own memmap-specific metadata keys shared by specs, runtime IO, and policy checks.
Usage: Import when constructing or validating memmap metadata payloads.
Boundary: Key names only; layout value normalization lives in sibling `layout`.
"""

# ============================================================================
# Types and Constants
# ============================================================================

MEMMAP_DTYPE_KEY = "memmap.dtype"
MEMMAP_FILES_KEY = "memmap.files"
MEMMAP_LAYOUT_KEY = "memmap.layout"
MEMMAP_MANIFEST_KEY = "memmap.manifest"
MEMMAP_MODE_KEY = "memmap.mode"
MEMMAP_OFFSET_KEY = "memmap.offset"
MEMMAP_ORDER_KEY = "memmap.order"
MEMMAP_SHAPE_KEY = "memmap.shape"
MEMMAP_SHARD_ROWS_KEY = "memmap.shard.rows"

"""Constants for the DolphinDB memmap example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_ddb_to_memmap_dir"
DEFAULT_TRADE_DATE = "2026-01-02"
MEMMAP_DIRNAME = "factor_memmap"
MANIFEST_NAME = "factors.manifest.json"
MEMMAP_SHAPE = (2, 3)
MEMMAP_DTYPE = "float32"
MEMMAP_FILES = ("part-0000.dat", "part-0001.dat", "part-0002.dat")
READ_FACTORS_RESOURCE_URI = "res://di-effect/examples/ddb/examples/read-factors@v1"

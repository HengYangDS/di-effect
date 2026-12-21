"""Archive-lake paths.

Responsibility: Name every path under an archive root.
Usage: Use from the reconciliation and a reader; a reader needs only ``MANIFEST`` and
``partition_name``.
Boundary: No file content and no write.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from di_effect_data.io.storage.archive.dataset import ArchiveDataset

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST = "_manifest.json"
PART_FILE = "part-0.parquet"

# ============================================================================
# Public API
# ============================================================================


def partition_name(dataset: ArchiveDataset, day: date) -> str:
    """Return a partition's directory name, ``<partition column>=<yyyy-MM-dd>``."""
    return f"{dataset.partition_column}={day.isoformat()}"

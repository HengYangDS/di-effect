"""Archive-lake paths and the writer lock.

Responsibility: Name every path under an archive root, and hold one dataset for one writer.
Usage: Use from the export and the reconciliation; a reader needs only ``MANIFEST`` and
``partition_name``.
Boundary: No file content; no lock for object storage.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Generator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from di_effect_core.optional.core import require_callable
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_stdlib.runtime.system import file_lock

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST = "_manifest.json"
LOCK = "_writer.lock"
STAGING = "_staging"
QUARANTINE = "_quarantine"
PART_FILE = "part-0.parquet"

# ============================================================================
# Public API
# ============================================================================


def partition_name(dataset: ArchiveDataset, day: date) -> str:
    """Return a partition's directory name, ``<partition column>=<yyyy-MM-dd>``."""
    return f"{dataset.partition_column}={day.isoformat()}"


@contextmanager
def hold_dataset(root: Path, dataset: ArchiveDataset) -> Generator[Path]:
    """Hold a dataset for one writer, and yield its directory.

    The lock is the operating system's, so it is released when the holder's process ends, also
    when it crashes.

    Yields:
        The dataset's directory, ``<root>/<dataset name>``, created when absent.

    Raises:
        ArchiveError: Another export or reconciliation holds the dataset.
    """
    home = root / dataset.name
    home.mkdir(parents=True, exist_ok=True)
    lock = file_lock(str(home / LOCK), timeout=0)
    acquire = require_callable(getattr(lock, "acquire", None), message="lock.acquire not found")
    release = require_callable(getattr(lock, "release", None), message="lock.release not found")
    try:
        acquire()
    except TimeoutError:
        raise ArchiveError(
            f"dataset {dataset.name!r} is held by another export or reconciliation"
        ) from None
    try:
        yield home
    finally:
        release()

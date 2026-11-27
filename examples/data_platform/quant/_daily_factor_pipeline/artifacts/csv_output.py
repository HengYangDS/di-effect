"""CSV output support for the quant daily factor example.

Responsibility: Local CSV output for example artifacts.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path

from di_effect_data.io.tabular.formats.csv.rows import write_csv_rows

# ============================================================================
# Private Helpers
# ============================================================================


def _write_csv(path: Path, rows: Iterable[Mapping[str, object]]) -> None:
    """Write csv."""
    write_csv_rows(path, rows, encoding="utf-8")

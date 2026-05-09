"""Query-IR SQL resource loading helpers.

Responsibility: Resolve SQL resources into normalized query text for IR builders.
Usage: Import when a caller needs SQL text from a query resource URI.
Boundary: No query-IR payload construction or execution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Public API
# ============================================================================


def load_query_sql_text(resource_uri: Optional[str]) -> Optional[str]:
    """Load SQL text for a query resource URI when available."""
    if not resource_uri:
        return None
    try:
        resolved = resolve_resource_path(resource_uri)
    except Exception:  # noqa: BLE001
        return None
    try:
        return read_text(Path(resolved), encoding='utf-8')
    except OSError:
        return None

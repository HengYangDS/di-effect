"""SQL text loading helpers.

Responsibility: Resolve filesystem paths or resource URIs into SQL text.
Usage: Import when an adapter executes SQL files rather than inline statements.
Boundary: No execution dispatch, mode resolution, or parameter assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Public API
# ============================================================================


def read_sql_file(path: str) -> str:
    """Read SQL contents from a file path or resource URI."""
    normalized = normalize_non_empty_str(path, field="path")
    resolved = resolve_resource_path(normalized, resource_type="sql")
    return read_text(resolved, encoding="utf-8")

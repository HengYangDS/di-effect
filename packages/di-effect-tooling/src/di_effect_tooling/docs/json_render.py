"""Canonical JSON rendering for DocOS generated artifacts.

Responsibility: Serialize repo-committed DocOS JSON to the repository's canonical form.
Usage: Import ``render_repo_json`` from DocOS generators that emit tracked JSON files.
Boundary: Pure in-memory serialization only; no file or subprocess access.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any

# ============================================================================
# Exports
# ============================================================================

__all__ = ['render_repo_json']

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_JSON_INDENT = 2

# ============================================================================
# Public API
# ============================================================================


def render_repo_json(payload: Any) -> str:
    """Render JSON text aligned with repository pretty-format-json policy."""
    return json.dumps(payload, indent=_REPO_JSON_INDENT, ensure_ascii=True) + '\n'

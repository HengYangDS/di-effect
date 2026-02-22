"""Shared helpers for pyproject.toml IO."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

from ._toml import load_toml_checked

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_project_table',
    'load_pyproject',
]

# ============================================================================
# Public API
# ============================================================================


def load_pyproject(path: Path) -> Dict[str, object]:
    """Load pyproject.toml data."""
    return load_toml_checked(path, context='pyproject.toml')


def load_project_table(path: Path) -> Optional[Dict[str, object]]:
    """Return [project] table when available."""
    data = load_pyproject(path)
    project = data.get('project')
    if not isinstance(project, dict):
        return None
    return project

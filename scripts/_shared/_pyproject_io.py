"""Shared helpers for pyproject.toml IO."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file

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
    try:
        return load_toml_file(str(path))
    except ConfigError as exc:
        message = f'pyproject.toml: {exc.message}'
        raise ValueError(message) from exc


def load_project_table(path: Path) -> Optional[Dict[str, object]]:
    """Return [project] table when available."""
    data = load_pyproject(path)
    project = data.get('project')
    if not isinstance(project, dict):
        return None
    return project

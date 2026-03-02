"""Pyproject loading helpers.

Responsibility: Load and validate pyproject.toml metadata for tooling.
Usage: Call load_pyproject/load_project_table with a pyproject path.
Boundary: Read-only parsing; no filesystem writes.
"""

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
    """Load pyproject.toml data.

    Args:
        path (Path): Pyproject file path.

    Returns:
        Dict[str, object]: Parsed pyproject data.

    Raises:
        ValueError: If the pyproject cannot be parsed.
    """
    try:
        return load_toml_file(str(path))
    except ConfigError as exc:
        message = f'pyproject.toml: {exc.message}'
        raise ValueError(message) from exc


def load_project_table(path: Path) -> Optional[Dict[str, object]]:
    """Return [project] table when available.

    Args:
        path (Path): Pyproject file path.

    Returns:
        Optional[Dict[str, object]]: Project table mapping.
    """
    data = load_pyproject(path)
    project = data.get('project')
    if not isinstance(project, dict):
        return None
    return project

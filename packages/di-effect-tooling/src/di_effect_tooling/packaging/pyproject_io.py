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


def load_project_table(path: Path, *, required: bool = True) -> Optional[Dict[str, object]]:
    """Return the ``[project]`` table.

    Args:
        path (Path): Pyproject file path.
        required (bool): Whether ``[project]`` must exist and be a mapping.

    Returns:
        Optional[Dict[str, object]]: Project table mapping when available.

    Raises:
        ValueError: If ``required`` is True and ``[project]`` is missing/invalid.
    """
    data = load_pyproject(path)
    if 'project' not in data:
        if required:
            raise ValueError('pyproject.toml: missing [project] table')
        return None
    project = data['project']
    if not isinstance(project, dict):
        if required:
            raise ValueError('pyproject.toml: [project] must be a table')
        return None
    return project

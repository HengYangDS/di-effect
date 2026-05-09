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
from typing import Mapping
from typing import Optional

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def load_pyproject(path: Path) -> Dict[str, object]:
    """Load pyproject.toml data."""
    try:
        return mapping_or_empty(load_toml_mapping(path, encoding='utf-8'))
    except (OSError, TypeError, ValueError) as exc:
        message = f'pyproject.toml: {exc}'
        raise ValueError(message) from exc


def load_project_table(path: Path, *, required: bool = True) -> Optional[Dict[str, object]]:
    """Return the ``[project]`` table."""
    data = load_pyproject(path)
    if 'project' not in data:
        if required:
            raise ValueError('pyproject.toml: missing [project] table')
        return None
    project = data['project']
    if not isinstance(project, Mapping):
        if required:
            raise ValueError('pyproject.toml: [project] must be a table')
        return None
    return mapping_or_empty(project)

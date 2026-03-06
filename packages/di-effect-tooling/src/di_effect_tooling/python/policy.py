"""Python policy helpers (SSOT).

Responsibility: Read Python version policy from pyproject tooling config.
Usage: Call load_python_config/get_python_default with the repo root.
Boundary: Read-only config parsing; no environment mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_tooling.packaging.pyproject_io import load_pyproject as load_pyproject_data

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_python_default',
    'load_pyproject',
    'load_python_config',
]

# ============================================================================
# Public API
# ============================================================================


def load_pyproject(root: Path) -> dict:
    """Load pyproject.toml data from the repo root.

    Args:
        root (Path): Repository root.

    Returns:
        dict: Parsed pyproject.toml data.
    """
    path = root / 'pyproject.toml'
    return load_pyproject_data(path)


def load_python_config(root: Path) -> Dict[str, str]:
    """Load the Python policy config from pyproject.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, str]: Parsed Python policy configuration.

    Raises:
        TypeError: If the expected tool.di_effect.python mapping is missing or invalid.
        ValueError: If any configured value is blank after trimming.
    """
    data = load_pyproject(root)
    try:
        tool = data['tool']
    except KeyError:
        raise TypeError('pyproject.toml tool section is missing or invalid') from None
    if not isinstance(tool, dict):
        raise TypeError('pyproject.toml tool section is missing or invalid')
    try:
        di_effect = tool['di_effect']
    except KeyError:
        raise TypeError('pyproject.toml tool.di_effect section is missing or invalid') from None
    if not isinstance(di_effect, dict):
        raise TypeError('pyproject.toml tool.di_effect section is missing or invalid')
    try:
        python_cfg = di_effect['python']
    except KeyError:
        raise TypeError(
            'pyproject.toml tool.di_effect.python section is missing or invalid'
        ) from None
    if not isinstance(python_cfg, dict):
        raise TypeError('pyproject.toml tool.di_effect.python section is missing or invalid')
    parsed: Dict[str, str] = {}
    for key, value in python_cfg.items():
        if not isinstance(value, str):
            raise TypeError('Python policy values must be strings')
        token = value.strip()
        if not token:
            raise ValueError('Python policy values must be non-empty strings')
        parsed[key] = token
    return parsed


def get_python_default(root: Path) -> str:
    """Return the default Python version from policy config.

    Args:
        root (Path): Repository root.

    Returns:
        str: Default Python version string.

    Raises:
        ValueError: If the default value is missing.
    """
    config = load_python_config(root)
    if 'default' not in config:
        raise ValueError('tool.di_effect.python.default is required')
    return config['default']

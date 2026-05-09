"""Python policy helpers (SSOT).

Responsibility: Read Python version policy from pyproject tooling config.
Usage: Call load_python_config/get_python_default with the repo root.
Boundary: Read-only config parsing; no environment mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.config.pyproject import require_repo_pyproject_mapping

# ============================================================================
# Public API
# ============================================================================


def load_python_config(root: Path) -> Dict[str, str]:
    """Load the Python policy config from pyproject."""
    python_cfg = require_repo_pyproject_mapping(
        root,
        path=('tool', 'di_effect', 'python'),
        message='pyproject.toml tool.di_effect.python section is missing or invalid',
    )
    parsed: Dict[str, str] = {}
    for key, value in python_cfg.items():
        if not isinstance(value, str):
            raise TypeError('Python policy values must be strings')
        token = value.strip()
        if not token:
            raise ValueError('Python policy values must be non-empty strings')
        parsed[key] = token
    return parsed


def require_python_config_value(
    config: Mapping[str, str],
    *,
    key: str,
    alternate_key: Optional[str] = None,
) -> str:
    """Return one required Python policy value."""
    value = config.get(key)
    if value:
        return value
    if alternate_key is not None:
        alternate = config.get(alternate_key)
        if alternate:
            return alternate
    raise ValueError(f'tool.di_effect.python.{key} is required')


def parse_python_major_minor(value: str, *, label: str) -> Tuple[int, int]:
    """Parse major.minor components from one Python version string."""
    parts = [int(item) for item in re.findall(r'\d+', value)[:2]]
    if not parts:
        raise ValueError(f'Invalid python version in {label}')
    if len(parts) == 1:
        parts.append(0)
    return parts[0], parts[1]


def require_python_config_version(
    config: Mapping[str, str],
    *,
    key: str,
    alternate_key: Optional[str] = None,
) -> Tuple[int, int]:
    """Return one required Python policy value parsed as major.minor."""
    return parse_python_major_minor(
        require_python_config_value(
            config,
            key=key,
            alternate_key=alternate_key,
        ),
        label=f'tool.di_effect.python.{key}',
    )


def get_python_default(root: Path) -> str:
    """Return the default Python version from policy config."""
    return require_python_config_value(load_python_config(root), key='default')

"""Shared helpers for Python version policy (SSOT)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_python_default',
    'load_pyproject',
    'load_python_config',
]

# ============================================================================
# Config
# ============================================================================

try:
    import tomllib
except ImportError:  # pragma: no cover - fallback for Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc

# ============================================================================
# Helpers
# ============================================================================


def load_pyproject(root: Path) -> dict:
    path = root / 'pyproject.toml'
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def load_python_config(root: Path) -> Dict[str, str]:
    data = load_pyproject(root)
    tool = data.get('tool')
    if not isinstance(tool, dict):
        raise TypeError('pyproject.toml tool section is missing or invalid')
    di_effect = tool.get('di_effect')
    if not isinstance(di_effect, dict):
        raise TypeError('pyproject.toml tool.di_effect section is missing or invalid')
    python_cfg = di_effect.get('python')
    if not isinstance(python_cfg, dict):
        raise TypeError('pyproject.toml tool.di_effect.python section is missing or invalid')
    parsed: Dict[str, str] = {}
    for key, value in python_cfg.items():
        if value is None:
            continue
        if not isinstance(value, str):
            raise TypeError('Python policy values must be strings')
        parsed[key] = value
    return parsed


def get_python_default(root: Path) -> str:
    config = load_python_config(root)
    value = config.get('default')
    if not value:
        raise ValueError('tool.di_effect.python.default is required')
    return value

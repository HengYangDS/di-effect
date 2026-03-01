"""Virtualenv helpers for MCP tooling."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Optional
from typing import Tuple

from scripts._shared._tooling import run_command

# ============================================================================
# Config
# ============================================================================

DEFAULT_MCP_VERSION = 'mcp>=1.0.0'

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_MCP_VERSION',
    'ensure_venv',
    'python_version',
    'resolve_mcp_python',
    'venv_python_path',
]

# ============================================================================
# Public API
# ============================================================================


def python_version(python_cmd: str) -> Tuple[int, int]:
    """Return the major/minor version for a Python executable."""
    return _python_version(python_cmd)


def venv_python_path(venv_path: str) -> str:
    """Return the python path inside a venv."""
    return _venv_python_path(venv_path)


def ensure_venv(
    venv_path: str,
    python_cmd: str,
    *,
    mcp_version: str = DEFAULT_MCP_VERSION,
    upgrade_pip: bool = True,
) -> str:
    """Ensure a virtual environment exists and return its python path."""
    return _ensure_venv(
        venv_path,
        python_cmd,
        mcp_version=mcp_version,
        upgrade_pip=upgrade_pip,
    )


def resolve_mcp_python(
    repo_root_path: str,
    mcp_python: Optional[str],
    python_cmd: str,
    ensure_venv_flag: bool,
) -> str:
    """Resolve which python executable should run MCP servers."""
    return _resolve_mcp_python(
        repo_root_path,
        mcp_python,
        python_cmd,
        ensure_venv_flag,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _python_version(python_cmd: str) -> Tuple[int, int]:
    """Return the major/minor version for a Python executable."""
    result = run_command(
        [python_cmd, '-c', "import sys; print('%s.%s' % sys.version_info[:2])"],
        capture_output=True,
    )
    if result.returncode != 0:
        message = 'Failed to query python version: {0}'.format(python_cmd)
        raise SystemExit(message)
    output = (result.stdout or '').strip()
    major, minor = output.split('.')
    return int(major), int(minor)


def _venv_python_path(venv_path: str) -> str:
    """Return the python path inside a venv."""
    if sys.platform.startswith('win'):
        return os.path.join(venv_path, 'Scripts', 'python.exe')
    return os.path.join(venv_path, 'bin', 'python')


def _ensure_venv(
    venv_path: str,
    python_cmd: str,
    *,
    mcp_version: str = DEFAULT_MCP_VERSION,
    upgrade_pip: bool = True,
) -> str:
    """Ensure a virtual environment exists and return its python path."""
    python_path = _venv_python_path(venv_path)
    if os.path.exists(python_path):
        return python_path
    Path(venv_path).mkdir(parents=True, exist_ok=True)
    run_command([python_cmd, '-m', 'venv', venv_path], check=True)
    if upgrade_pip:
        run_command([python_path, '-m', 'pip', 'install', '--upgrade', 'pip'], check=True)
    run_command([python_path, '-m', 'pip', 'install', mcp_version], check=True)
    return python_path


def _resolve_mcp_python(
    repo_root_path: str,
    mcp_python: Optional[str],
    python_cmd: str,
    ensure_venv_flag: bool,
) -> str:
    """Resolve which python executable should run MCP servers."""
    if mcp_python:
        return mcp_python
    candidate = _venv_python_path(os.path.join(repo_root_path, 'var', 'venvs', 'mcp'))
    if os.path.exists(candidate):
        return candidate
    if not ensure_venv_flag:
        return python_cmd
    major, minor = _python_version(python_cmd)
    if (major, minor) < (3, 10):
        raise SystemExit(
            'Python >= 3.10 required for MCP venv. '
            'Run with a 3.10+ interpreter or pass --mcp-python <path>.'
        )
    venv_path = os.path.join(repo_root_path, 'var', 'venvs', 'mcp')
    return _ensure_venv(venv_path, python_cmd)

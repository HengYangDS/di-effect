"""Shared MCP helpers for installer and verification scripts.

Responsibility: Provide MCP path defaults and install helpers.
Usage: Imported by MCP installer and smoke-test scripts.
Boundary: Local file system access and subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

# ============================================================================
# Config
# ============================================================================

DEFAULT_PYCHARM_VERSION = 'PyCharm2025.3'
DEFAULT_MCP_VERSION = 'mcp>=1.0.0'
DEFAULT_REPO_ROOT_DEPTH = 3

# ============================================================================
# Helpers
# ============================================================================


def _default_repo_root() -> Path:
    """Return the repo root by walking upward from this file.

    Returns:
        Path: Repository root path.
    """
    here = Path(__file__).resolve()
    for _ in range(DEFAULT_REPO_ROOT_DEPTH):
        if (here / 'pyproject.toml').exists():
            return here
        if here.parent == here:
            break
        here = here.parent
    return Path(__file__).resolve().parents[2]


def _default_pycharm_root() -> str:
    """Return the default PyCharm config root for the host platform.

    Returns:
        str: PyCharm config root path.
    """
    home = os.path.expanduser('~')
    if sys.platform.startswith('win'):
        base = os.environ.get('APPDATA', home)
        return os.path.join(base, 'JetBrains', DEFAULT_PYCHARM_VERSION)
    if sys.platform == 'darwin':
        return os.path.join(
            home, 'Library', 'Application Support', 'JetBrains', DEFAULT_PYCHARM_VERSION
        )
    return os.path.join(home, '.config', 'JetBrains', DEFAULT_PYCHARM_VERSION)


def _default_junie_path() -> str:
    """Return the default Junie MCP config path.

    Returns:
        str: Junie MCP config path.
    """
    return os.path.join(os.path.expanduser('~'), '.junie', 'mcp', 'mcp.json')


def _default_ai_path() -> str:
    """Return the default AI Assistant MCP config path.

    Returns:
        str: AI Assistant MCP config path.
    """
    return os.path.join(os.path.expanduser('~'), '.ai', 'mcp', 'mcp.json')


def _ensure_dir(path: str) -> None:
    """Ensure a directory exists.

    Args:
        path (str): Directory path.
    """
    if not os.path.isdir(path):
        os.makedirs(path)


def _normalize_posix(path: str) -> str:
    """Normalize a path string to POSIX-style separators.

    Args:
        path (str): Path string.

    Returns:
        str: Normalized POSIX path.
    """
    normalized = path.replace('\\', '/')
    return re.sub('/{2,}', '/', normalized)


def _read_json(path: str) -> Optional[object]:
    """Read JSON from a file path or return None if empty or missing.

    Args:
        path (str): JSON file path.

    Returns:
        Optional[object]: Parsed JSON payload.
    """
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8-sig') as handle:
        raw = handle.read()
    if not raw.strip():
        return None
    return json.loads(raw)


def _write_json(path: str, payload: object) -> None:
    """Write JSON payload to a file path.

    Args:
        path (str): JSON file path.
        payload (object): JSON-serializable payload.
    """
    text = json.dumps(payload, indent=2)
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def _python_version(python_cmd: str) -> Tuple[int, int]:
    """Return the major/minor version for a Python executable.

    Args:
        python_cmd (str): Python executable path.

    Returns:
        Tuple[int, int]: Major and minor version.
    """
    output = subprocess.check_output(
        [python_cmd, '-c', "import sys; print('%s.%s' % sys.version_info[:2])"],
        universal_newlines=True,
    ).strip()
    major, minor = output.split('.')
    return int(major), int(minor)


def _ensure_venv(venv_path: str, python_cmd: str) -> str:
    """Ensure a virtual environment exists and return its python path.

    Args:
        venv_path (str): Virtual environment path.
        python_cmd (str): Python executable path.

    Returns:
        str: Virtual environment python path.
    """
    if sys.platform.startswith('win'):
        python_path = os.path.join(venv_path, 'Scripts', 'python.exe')
    else:
        python_path = os.path.join(venv_path, 'bin', 'python')
    if os.path.exists(python_path):
        return python_path
    _ensure_dir(venv_path)
    subprocess.check_call([python_cmd, '-m', 'venv', venv_path])
    subprocess.check_call([python_path, '-m', 'pip', 'install', '--upgrade', 'pip'])
    subprocess.check_call([python_path, '-m', 'pip', 'install', DEFAULT_MCP_VERSION])
    return python_path


def _load_template(path: str, repo_root: str, mcp_python: str) -> Dict[str, object]:
    """Load and interpolate an MCP server config template.

    Args:
        path (str): Template path.
        repo_root (str): Repository root.
        mcp_python (str): MCP python path.

    Returns:
        Dict[str, object]: Parsed template payload.
    """
    with open(path, 'r', encoding='utf-8') as handle:
        template = handle.read()
    template = template.replace('${REPO_ROOT}', _normalize_posix(repo_root))
    template = template.replace('${MCP_PYTHON}', _normalize_posix(mcp_python))
    template = template.replace('${PATHSEP}', os.pathsep)
    return json.loads(template)

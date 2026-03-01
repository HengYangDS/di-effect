"""MCP path helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional

from scripts._shared._script_utils import build_pythonpath as _script_build_pythonpath
from scripts._shared._script_utils import normalize_slash_path as _script_normalize_slash_path
from scripts._shared._script_utils import repo_root as _script_repo_root

# ============================================================================
# Config
# ============================================================================

TEMPLATES_DIR = Path('tools') / 'mcp' / 'templates'
TEMPLATE_FILE = 'mcp.json'
SHARED_TEMPLATE_FILE = 'mcp.shared.json'

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_repo_pythonpath',
    'normalize_pythonpath',
    'normalize_slash_path',
    'repo_root',
    'resolve_repo_root',
    'shared_template_path',
    'template_path',
]

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the repository root path."""
    return _script_repo_root()


def resolve_repo_root(value: Optional[str] = None) -> Path:
    """Resolve a repo root override or fall back to the canonical root."""
    if value:
        return Path(value).expanduser().resolve()
    return repo_root()


def build_repo_pythonpath(root: Optional[Path] = None) -> str:
    """Return the repo PYTHONPATH string."""
    return _script_build_pythonpath(root or repo_root())


def normalize_slash_path(value: str) -> str:
    """Normalize path separators to forward slashes."""
    return _script_normalize_slash_path(value)


def normalize_pythonpath(value: str) -> str:
    """Normalize each entry in a PATH-like string to forward slashes."""
    if not value:
        return value
    parts = [part for part in value.split(os.pathsep) if part]
    normalized = [normalize_slash_path(part) for part in parts]
    return os.pathsep.join(normalized)


def template_path(root: Optional[Path] = None) -> Path:
    """Return the MCP config template path."""
    return (root or repo_root()) / TEMPLATES_DIR / TEMPLATE_FILE


def shared_template_path(root: Optional[Path] = None) -> Path:
    """Return the MCP shared overlay template path."""
    return (root or repo_root()) / TEMPLATES_DIR / SHARED_TEMPLATE_FILE


# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    """Backward-compatible alias for repo_root."""
    return repo_root()


def _resolve_repo_root(value: Optional[str] = None) -> Path:
    """Backward-compatible alias for resolve_repo_root."""
    return resolve_repo_root(value)


def _build_repo_pythonpath(root: Optional[Path] = None) -> str:
    """Backward-compatible alias for build_repo_pythonpath."""
    return build_repo_pythonpath(root)


def _normalize_slash_path(value: str) -> str:
    """Backward-compatible alias for normalize_slash_path."""
    return normalize_slash_path(value)


def _normalize_pythonpath(value: str) -> str:
    """Backward-compatible alias for normalize_pythonpath."""
    return normalize_pythonpath(value)


def _template_path(root: Optional[Path] = None) -> Path:
    """Backward-compatible alias for template_path."""
    return template_path(root)


def _shared_template_path(root: Optional[Path] = None) -> Path:
    """Backward-compatible alias for shared_template_path."""
    return shared_template_path(root)

"""MCP bootstrap helpers.

Responsibility: Apply repo PYTHONPATH for MCP runtime tools.
Usage: Call apply_repo_pythonpath before initializing MCP clients.
Boundary: No external command execution; sys.path only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Union

from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import build_pythonpath as _build_pythonpath
from di_effect_tooling.repo.root import resolve_repo_root as _resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_repo_pythonpath',
    'build_pythonpath',
    'resolve_repo_root',
]

# ============================================================================
# Public API
# ============================================================================


def apply_repo_pythonpath(script_path: Optional[Path] = None) -> Path:
    """Apply repo PYTHONPATH entries to sys.path and return repo root.

    Args:
        script_path (Optional[Path]): Script path used to resolve the repo root.

    Returns:
        Path: Resolved repo root path.
    """
    target = script_path or Path(__file__)
    return bootstrap_script(target, include_packages=True)


def build_pythonpath(root: Optional[Path] = None, include_root: bool = True) -> str:
    """Return the repo PYTHONPATH for MCP entrypoints.

    Args:
        root (Optional[Path]): Repository root override.
        include_root (bool): Whether to include the repo root itself.

    Returns:
        str: Resolved PYTHONPATH string.
    """
    return _build_pythonpath(root=root, include_root=include_root)


def resolve_repo_root(start: Optional[Union[str, Path]] = None) -> Path:
    """Resolve the repository root for MCP entrypoints.

    Args:
        start (Optional[Union[str, Path]]): Starting path override.

    Returns:
        Path: Resolved repository root.
    """
    return _resolve_repo_root(start)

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
from di_effect_tooling.repo.pythonpath import build_pythonpath
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_repo_pythonpath',
    'build_repo_pythonpath',
    'resolve_checkout_root',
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


def build_repo_pythonpath(root: Optional[Path] = None, include_root: bool = True) -> str:
    """Return the repo-local PYTHONPATH for one checkout.

    Args:
        root (Optional[Path]): Optional checkout root override.
        include_root (bool): Whether the checkout root itself should be included.

    Returns:
        str: Repo-local ``PYTHONPATH`` value for the checkout.
    """
    return build_pythonpath(root, include_root=include_root)


def resolve_checkout_root(start: Optional[Union[str, Path]] = None) -> Path:
    """Resolve the active checkout root for MCP entrypoints.

    Args:
        start (Optional[Union[str, Path]]): Optional path where repo-root discovery should begin.

    Returns:
        Path: Resolved checkout root for the current MCP entrypoint.
    """
    return resolve_repo_root(start)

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

from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_repo_pythonpath',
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

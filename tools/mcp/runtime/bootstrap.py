"""Bootstrap helpers for MCP tooling."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script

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
    """Apply repo PYTHONPATH entries to sys.path and return repo root."""
    target = script_path or Path(__file__)
    return bootstrap_script(target, include_packages=True)


# ============================================================================
# Helpers
# ============================================================================


def _apply_repo_pythonpath(script_path: Optional[Path] = None) -> Path:
    """Backward-compatible alias for apply_repo_pythonpath."""
    return apply_repo_pythonpath(script_path)

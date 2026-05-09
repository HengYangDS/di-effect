"""Shared repo path resolution helpers.

Responsibility: Normalize absolute and repo-relative path inputs.
Usage: Import from scripts and tooling modules that accept path CLI options.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


def resolve_repo_path(root: Path, value: str) -> Path:
    """Resolve a potentially relative path from repository root."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def resolve_optional_repo_path(root: Path, value: str) -> Optional[Path]:
    """Resolve optional path text into absolute path."""
    text = str(value).strip()
    if not text:
        return None
    return resolve_repo_path(root, text)


def resolve_repo_input_path(root: Path, value: str) -> Optional[Path]:
    """Resolve one CLI path input, returning empty when the OS rejects it."""
    try:
        return resolve_optional_repo_path(root, value)
    except OSError:
        return None

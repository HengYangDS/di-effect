"""Bootstrap paths for scripts package imports."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

# ============================================================================
# Config
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[1]

# ============================================================================
# Helpers
# ============================================================================


def _add_repo_root(root: Path) -> None:
    """Ensure repo root is on sys.path."""
    root_value = str(root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)


def _add_package_paths(root: Path) -> None:
    """Ensure package src paths are on sys.path."""
    packages_dir = root / 'packages'
    if not packages_dir.is_dir():
        return
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if not src.is_dir():
            continue
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)


def _bootstrap_paths() -> bool:
    """Bootstrap repo and package paths for scripts."""
    _add_repo_root(_REPO_ROOT)
    _add_package_paths(_REPO_ROOT)
    return True


# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAPPED = _bootstrap_paths()

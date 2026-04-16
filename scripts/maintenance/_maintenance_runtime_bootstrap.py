"""Bootstrap checkout-local runtime visibility for maintenance entrypoints.

Responsibility: Make tracked repo root and package sources visible before package helper imports.
Usage: Import this module first from maintenance script entrypoints executed by path.
Boundary: Adjust Python import visibility only; no CLI execution or report generation.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path
from typing import List

# ============================================================================
# Exports
# ============================================================================

__all__: List[str] = []

# ============================================================================
# Helpers
# ============================================================================


def _resolve_repo_root(script_path: Path) -> Path:
    """Resolve the repository root for one script path."""
    resolved = script_path.resolve()
    for parent in resolved.parents:
        if (parent / 'packages').is_dir() and (parent / 'scripts').is_dir():
            return parent
    return resolved.parent


def _extend_loaded_package_paths(base_dir: Path) -> None:
    """Extend loaded package paths so repo sources shadow older installs."""
    for module_name, module in tuple(sys.modules.items()):
        package_paths = getattr(module, '__path__', None)
        if package_paths is None:
            continue
        candidate_dir = base_dir.joinpath(*module_name.split('.'))
        if not (candidate_dir / '__init__.py').is_file():
            continue
        candidate = str(candidate_dir)
        if candidate in package_paths:
            continue
        try:
            package_paths.append(candidate)
        except AttributeError:
            module.__path__ = [*package_paths, candidate]


def _bootstrap_import_paths(script_path: Path) -> bool:
    """Bootstrap repo root and package src paths before package imports."""
    repo_root = _resolve_repo_root(script_path)
    root_value = str(repo_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    _extend_loaded_package_paths(repo_root)
    packages_dir = repo_root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src_dir = entry / 'src'
            if not src_dir.is_dir():
                continue
            src_value = str(src_dir)
            if src_value not in sys.path:
                sys.path.insert(0, src_value)
            _extend_loaded_package_paths(src_dir)
    importlib.invalidate_caches()
    return True


# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAP_READY = _bootstrap_import_paths(Path(__file__))

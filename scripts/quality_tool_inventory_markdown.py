"""Compatibility wrappers for shared quality tooling inventory Markdown helpers.

Responsibility: Preserve script-local compatibility while delegating Markdown rendering to package helpers.
Usage: Import from script surfaces that still expect the legacy Markdown wrapper.
Boundary: Bootstrap checkout-local package visibility and delegate; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict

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


def _extend_loaded_package_paths(src_dir: Path) -> None:
    """Extend loaded package paths so repo sources shadow older installs."""
    for module_name, module in tuple(sys.modules.items()):
        package_paths = getattr(module, '__path__', None)
        if package_paths is None:
            continue
        candidate_dir = src_dir.joinpath(*module_name.split('.'))
        if not (candidate_dir / '__init__.py').is_file():
            continue
        candidate = str(candidate_dir)
        if candidate in package_paths:
            continue
        try:
            package_paths.append(candidate)
        except AttributeError:
            module.__path__ = [*package_paths, candidate]


def _bootstrap_import_paths(script_path: Path) -> None:
    """Bootstrap repo root and package src paths before package imports."""
    repo_root = _resolve_repo_root(script_path)
    root_value = str(repo_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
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


@lru_cache(maxsize=1)
def _bootstrap_repo_runtime() -> Path:
    """Bootstrap checkout-local runtime paths once per process."""
    _bootstrap_import_paths(Path(__file__))
    from di_effect_tooling.repo.bootstrap import bootstrap_script

    return bootstrap_script(Path(__file__))


def _render_quality_tool_inventory_markdown_surface(payload: Dict[str, object]) -> str:
    """Render quality tooling inventory payload through the compatibility surface."""
    _bootstrap_repo_runtime()
    from di_effect_tooling.repo.quality_tool_inventory_markdown import (
        render_quality_tool_inventory_markdown,
    )

    return render_quality_tool_inventory_markdown(payload)

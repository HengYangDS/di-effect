"""Compatibility wrappers for shared quality tooling inventory analysis helpers.

Responsibility: Preserve script-local compatibility while delegating inventory logic to package helpers.
Usage: Import from script surfaces that still expect quality inventory analysis wrappers.
Boundary: Bootstrap checkout-local package visibility and delegate; no standalone CLI behavior.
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


def _collect_lint_config_inventory_surface(root: Path) -> Dict[str, object]:
    """Collect lint configuration inventory through the compatibility surface."""
    _bootstrap_repo_runtime()
    from di_effect_tooling.repo.quality_tool_inventory_lint_configs import (
        collect_lint_config_inventory,
    )

    return collect_lint_config_inventory(root)


def _collect_script_inventory_surface(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    *,
    load_governance_kernel_profile_fn=None,
) -> Dict[str, object]:
    """Collect script coverage inventory through the compatibility surface."""
    _bootstrap_repo_runtime()
    if load_governance_kernel_profile_fn is None:
        from di_effect_tooling.repo.governance_kernel import (
            load_governance_kernel_profile as load_governance_kernel_profile_fn,
        )
    from di_effect_tooling.repo.quality_tool_inventory_script_coverage import (
        collect_script_inventory,
    )

    return collect_script_inventory(
        root,
        policy_inventory,
        pre_commit_inventory,
        justfile_inventory,
        load_governance_kernel_profile_fn=load_governance_kernel_profile_fn,
    )


def _collect_tool_stack_inventory_surface(
    *,
    tool_stack_registry=None,
    launcher_kinds=None,
    runtime_surface_fn=None,
) -> Dict[str, object]:
    """Collect tool stack inventory through the compatibility surface."""
    _bootstrap_repo_runtime()
    from di_effect_tooling.repo.quality_tool_inventory_tool_stacks import (
        collect_tool_stack_inventory,
    )
    from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
    from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS
    from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

    return collect_tool_stack_inventory(
        tool_stack_registry=TOOL_STACK_REGISTRY
        if tool_stack_registry is None
        else tool_stack_registry,
        launcher_kinds=TOOL_STACK_LAUNCHER_KINDS if launcher_kinds is None else launcher_kinds,
        runtime_surface_fn=tool_stack_runtime_surface
        if runtime_surface_fn is None
        else runtime_surface_fn,
    )

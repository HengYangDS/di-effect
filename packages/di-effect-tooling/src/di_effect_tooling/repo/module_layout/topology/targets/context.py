"""Module-layout target-resolution context helpers.

Responsibility: Resolve module-layout contexts, contracts, and path-specific call exceptions.
Usage: Import from module-layout checkers, rules, and focused target-resolution tests.
Boundary: Context classification only; target-set expansion stays in sibling selection helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.context.exports import context_exports_policy
from di_effect_tooling.repo.module_layout.contract import ModuleLayoutContract
from di_effect_tooling.repo.module_layout.contract import context_contract
from di_effect_tooling.repo.module_layout.policy_parsing import string_tuple
from di_effect_tooling.repo.module_layout.topology.targets.matching import _relative_posix
from di_effect_tooling.repo.module_layout.topology.targets.matching import _target_spec_matches
from di_effect_tooling.repo.module_layout.topology.targets.policy import _path_exception_specs
from di_effect_tooling.repo.module_layout.topology.targets.policy import _spec_paths
from di_effect_tooling.repo.module_layout.topology.targets.policy import _target_specs
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Public API
# ============================================================================


def resolve_module_layout_context(root: Path, path: Path, policy: dict) -> str:
    """Return the canonical module-layout context for one path."""
    rel = _relative_posix(root, path)
    if rel is None:
        return 'other'
    for spec in _target_specs(policy):
        if _target_spec_matches(rel, path, spec):
            return str(spec.get('context', 'other') or 'other')
    return 'other'


def is_module_layout_target(root: Path, path: Path, policy: dict) -> bool:
    """Return whether one path is governed by module-layout policy."""
    return resolve_module_layout_context(root, path, policy) != 'other'


def resolve_module_layout_contract(
    root: Path,
    path: Path,
    policy: dict,
) -> Optional[ModuleLayoutContract]:
    """Return the resolved local contract for one governed path."""
    context = resolve_module_layout_context(root, path, policy)
    if context == 'other':
        return None
    return context_contract(policy, context)


def resolve_module_layout_exports_policy(
    root: Path,
    path: Path,
    policy: dict,
    *,
    context: Optional[str] = None,
) -> str:
    """Return the active export-surface policy for one governed path."""
    resolved_context = context or resolve_module_layout_context(root, path, policy)
    return context_exports_policy(policy, resolved_context)


def path_allowed_top_level_calls(root: Path, path: Path, policy: dict) -> Tuple[str, ...]:
    """Return path-specific top-level call exceptions."""
    rel = _relative_posix(root, path)
    if rel is None:
        return ()
    calls: List[str] = []
    for item in _path_exception_specs(policy):
        if not matches_any_path_glob(rel, _spec_paths(item)):
            continue
        for call_name in string_tuple(item.get('calls')):
            if call_name not in calls:
                calls.append(call_name)
    return tuple(calls)

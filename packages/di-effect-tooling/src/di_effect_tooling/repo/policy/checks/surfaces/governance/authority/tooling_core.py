"""Tooling core-authority issue collection helpers.

Responsibility: govern runtime-heavy tooling lanes so drift from the canonical di-effect-core
kernel becomes explicit migration debt instead of silent parallel substrate growth.
Usage: import from package-owned CLI surfaces or focused governance tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from datetime import date
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import FrozenSet
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.runtime.time import utc_today

from ._tooling_core.policy.loading import load_tooling_core_authority_policy
from ._tooling_core.policy.model.authority import ToolingCoreAuthorityLane
from ._tooling_core.policy.model.authority import ToolingCoreAuthorityLaneRoot

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Tooling core authority'
_DISCOVERY_ROOT_ONLY = 'root_only'
_STATUS_MIGRATION_INVENTORY = 'migration_inventory'
_STATUS_CONVERGED = 'converged'

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_check_hint() -> str:
    """Return the cached check hint derived from the canonical policy."""
    return _load_module_state().check_hint


def collect_tooling_core_authority_issues(root: Path) -> List[str]:
    """Collect tooling core-authority drift issues for one repository root."""
    state = _load_module_state()
    issues: List[str] = []
    discovered_lane_paths = _discover_candidate_lane_paths(
        root,
        authority_roots=state.authority_roots,
        minimum_python_files=state.minimum_python_files,
        supported_suffixes=state.supported_suffixes,
    )
    declared_lane_paths = frozenset(state.declared_lanes_by_path)
    issues.extend(
        _collect_declared_lane_issues(
            root,
            state=state,
            discovered_lane_paths=discovered_lane_paths,
        )
    )
    for lane_path in sorted(discovered_lane_paths - declared_lane_paths):
        issues.append(
            f'runtime-heavy tooling lane is not governed by tooling core-authority policy: {lane_path}'
        )
    issues.extend(_collect_converged_lane_issues(root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ToolingCoreAuthorityModuleState:
    """One immutable tooling core-authority module-state snapshot."""

    check_hint: str
    supported_suffixes: Tuple[str, ...]
    minimum_python_files: int
    migration_inventory_review_window_days: int
    authority_roots: Tuple[ToolingCoreAuthorityLaneRoot, ...]
    declared_lanes: Tuple[ToolingCoreAuthorityLane, ...]
    declared_lanes_by_path: Mapping[str, ToolingCoreAuthorityLane]
    core_family_prefixes: Mapping[str, Tuple[str, ...]]


@lru_cache(maxsize=1)
def _load_module_state() -> _ToolingCoreAuthorityModuleState:
    policy = load_tooling_core_authority_policy()
    return _ToolingCoreAuthorityModuleState(
        check_hint=policy.guidance_hint,
        supported_suffixes=policy.scan_suffixes,
        minimum_python_files=policy.minimum_python_files,
        migration_inventory_review_window_days=policy.migration_inventory_review_window_days,
        authority_roots=policy.authority_roots,
        declared_lanes=policy.lanes,
        declared_lanes_by_path={lane.path.as_posix(): lane for lane in policy.lanes},
        core_family_prefixes={
            family.name: family.module_prefixes for family in policy.core_families
        },
    )


def _discover_candidate_lane_paths(
    root: Path,
    *,
    authority_roots: Tuple[ToolingCoreAuthorityLaneRoot, ...],
    minimum_python_files: int,
    supported_suffixes: Tuple[str, ...],
) -> FrozenSet[str]:
    discovered: Set[str] = set()
    for authority_root in authority_roots:
        base = root / authority_root.path
        if authority_root.discovery == _DISCOVERY_ROOT_ONLY:
            if (
                _python_file_count(base, supported_suffixes=supported_suffixes)
                >= minimum_python_files
            ):
                discovered.add(authority_root.path.as_posix())
            continue
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir(), key=lambda path: path.name):
            if not child.is_dir() or child.name.startswith('__'):
                continue
            if (
                _python_file_count(child, supported_suffixes=supported_suffixes)
                < minimum_python_files
            ):
                continue
            discovered.add(child.relative_to(root).as_posix())
    return frozenset(discovered)


def _collect_declared_lane_issues(
    root: Path,
    *,
    state: _ToolingCoreAuthorityModuleState,
    discovered_lane_paths: FrozenSet[str],
) -> List[str]:
    issues: List[str] = []
    today = utc_today()
    for lane_path in sorted(state.declared_lanes_by_path):
        lane = state.declared_lanes_by_path[lane_path]
        full_path = root / lane.path
        if not full_path.is_dir():
            issues.append(f'declared tooling core-authority lane is missing on disk: {lane_path}')
            continue
        python_file_count = _python_file_count(
            full_path,
            supported_suffixes=state.supported_suffixes,
        )
        if python_file_count < state.minimum_python_files:
            issues.append(
                'declared tooling core-authority lane does not satisfy '
                f'minimum_python_files={state.minimum_python_files}: {lane_path}'
            )
        if lane_path not in discovered_lane_paths:
            issues.append(
                f'declared tooling core-authority lane does not resolve under configured '
                f'authority roots: {lane_path}'
            )
        if lane.status == _STATUS_MIGRATION_INVENTORY:
            issues.extend(
                _collect_migration_inventory_review_issues(
                    lane,
                    today=today,
                    review_window_days=state.migration_inventory_review_window_days,
                )
            )
    return issues


def _collect_migration_inventory_review_issues(
    lane: ToolingCoreAuthorityLane,
    *,
    today: date,
    review_window_days: int,
) -> List[str]:
    review_by = lane.review_by
    if review_by is None:
        return [f'migration-inventory tooling lane is missing review_by: {lane.path.as_posix()}']
    if review_by < today:
        return [
            f'migration-inventory tooling lane review deadline expired on {review_by.isoformat()}: '
            f'{lane.path.as_posix()}'
        ]
    review_cutoff = today + timedelta(days=review_window_days)
    if review_by <= review_cutoff:
        return [
            f'migration-inventory tooling lane enters the {review_window_days}-day review '
            f'window on {review_by.isoformat()}: {lane.path.as_posix()}'
        ]
    return []


def _collect_converged_lane_issues(root: Path) -> List[str]:
    state = _load_module_state()
    issues: List[str] = []
    for lane_path in sorted(state.declared_lanes_by_path):
        lane = state.declared_lanes_by_path[lane_path]
        if lane.status != _STATUS_CONVERGED:
            continue
        observed, parse_issues = _collect_observed_core_families(
            root,
            lane.path,
            supported_suffixes=state.supported_suffixes,
            core_family_prefixes=state.core_family_prefixes,
        )
        issues.extend(parse_issues)
        missing = tuple(family for family in lane.required_core_families if family not in observed)
        if not missing:
            continue
        issues.append(
            'converged tooling lane missing required core families '
            f'[{_render_family_names(missing)}]: {lane_path} '
            f'(observed: {_render_family_names(tuple(sorted(observed)))})'
        )
    return issues


def _collect_observed_core_families(
    root: Path,
    lane_path: Path,
    *,
    supported_suffixes: Tuple[str, ...],
    core_family_prefixes: Mapping[str, Tuple[str, ...]],
) -> Tuple[FrozenSet[str], Tuple[str, ...]]:
    base = root / lane_path
    if not base.is_dir():
        return frozenset(), ()
    issues: List[str] = []
    observed: Set[str] = set()
    for path in iter_repo_paths_by_suffix(base, suffixes=supported_suffixes):
        rel_path = path.relative_to(root).as_posix()
        modules, parse_issue = _collect_import_modules(path, rel_path)
        if parse_issue is not None:
            issues.append(parse_issue)
            continue
        for module_name in modules:
            observed.update(
                _module_core_families(
                    module_name,
                    core_family_prefixes=core_family_prefixes,
                )
            )
    return frozenset(observed), tuple(issues)


def _collect_import_modules(
    path: Path,
    rel_path: str,
) -> Tuple[Tuple[str, ...], Optional[str]]:
    text = read_text(path, encoding='utf-8')
    try:
        tree = ast.parse(text, filename=rel_path)
    except SyntaxError as exc:
        return (
            (),
            '{}:{} could not be parsed while scanning tooling core authority: {}'.format(
                rel_path,
                int(exc.lineno or 1),
                str(exc.msg or 'syntax error'),
            ),
        )
    modules: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names if alias.name)
            continue
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module)
    return tuple(sorted(modules)), None


def _module_core_families(
    module_name: str,
    *,
    core_family_prefixes: Mapping[str, Tuple[str, ...]],
) -> Tuple[str, ...]:
    matches = []
    for family_name, prefixes in core_family_prefixes.items():
        if any(_module_matches_prefix(module_name, prefix) for prefix in prefixes):
            matches.append(family_name)
    return tuple(matches)


def _module_matches_prefix(module_name: str, prefix: str) -> bool:
    token = str(module_name or '').strip()
    boundary = str(prefix or '').strip()
    return bool(token and boundary) and (token == boundary or token.startswith(boundary + '.'))


def _python_file_count(path: Path, *, supported_suffixes: Tuple[str, ...]) -> int:
    if not path.is_dir():
        return 0
    return sum(1 for _ in iter_repo_paths_by_suffix(path, suffixes=supported_suffixes))


def _render_family_names(names: Tuple[str, ...]) -> str:
    return ', '.join(names) if names else 'none'

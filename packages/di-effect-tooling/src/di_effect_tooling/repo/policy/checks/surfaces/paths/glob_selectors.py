"""Path-glob selector policy helpers.

Responsibility: enforce shared repo-relative path-glob matcher usage in governed selector surfaces.
Usage: import from package-owned CLI surfaces or contract tests.
Boundary: repository issue collection only; no script bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_existing_allowlist_entries
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_stale_allowlist_issues

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Path-glob selectors'
CHECK_HINT = (
    'use di_effect_tooling.repo.runtime.paths.globs in repo-relative selector surfaces '
    'and keep native fnmatch limited to approved exceptions'
)
SELECTOR_SURFACE_PATHS = (
    'packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/freshness.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/topology/targets/matching.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/model/selectors.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/runtime/exceptions.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/runtime/targets.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/skill_activation.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/cross_platform.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/py36.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/structure/rebalance.py',
    'packages/di-effect-tooling/src/di_effect_tooling/tests/changed/selection.py',
)
ALLOWED_NATIVE_FNMATCH_PATHS = (
    'packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/pyan.py',
)
NATIVE_FNMATCH_SCAN_ROOTS = (
    'packages/di-effect-tooling/src',
    'packages/di-effect-stdlib/src',
)
_SOURCE_SUFFIXES = ('.py',)
_FNMATCH_CALL_RE = re.compile(r'\bfnmatch(?:case)?\s*\(')
_FNMATCH_IMPORT_RE = re.compile(r'(^|\n)(?:import fnmatch|from fnmatch import )')
_SHARED_PATH_GLOB_RUNTIME_MODULE = 'repo.runtime.paths.globs'
_SHARED_PATH_GLOB_IMPORT_RE = re.compile(
    r'(^|\n)\s*(?:from\s+[\w\.]*{0}\s+import\s+|import\s+[\w\.]*{0}\b)'.format(
        re.escape(_SHARED_PATH_GLOB_RUNTIME_MODULE)
    )
)

# ============================================================================
# Public API
# ============================================================================


def collect_path_glob_selector_issues(
    root: Path,
    *,
    selector_surface_paths: Optional[Sequence[str]] = None,
    allowed_native_fnmatch_paths: Optional[Sequence[str]] = None,
    native_fnmatch_scan_roots: Optional[Sequence[str]] = None,
) -> List[str]:
    """Collect selector-policy issues for one repository root."""
    selected_surfaces = tuple(
        SELECTOR_SURFACE_PATHS if selector_surface_paths is None else selector_surface_paths
    )
    allowed_fnmatch = frozenset(
        ALLOWED_NATIVE_FNMATCH_PATHS
        if allowed_native_fnmatch_paths is None
        else allowed_native_fnmatch_paths
    )
    scan_roots = tuple(
        NATIVE_FNMATCH_SCAN_ROOTS
        if native_fnmatch_scan_roots is None
        else native_fnmatch_scan_roots
    )
    issues = _collect_selector_surface_issues(root, selector_surface_paths=selected_surfaces)
    issues.extend(
        _collect_native_fnmatch_issues(
            root,
            allowed_native_fnmatch_paths=allowed_fnmatch,
            native_fnmatch_scan_roots=scan_roots,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_selector_surface_issues(
    root: Path,
    *,
    selector_surface_paths: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for rel_path in selector_surface_paths:
        text = _read_repo_text(root, rel_path)
        if text is None:
            issues.append(f'missing selector surface: {rel_path}')
            continue
        if _uses_native_fnmatch(text):
            issues.append(f'selector surface still uses native fnmatch: {rel_path}')
        if _SHARED_PATH_GLOB_IMPORT_RE.search(text) is None:
            issues.append(f'selector surface missing shared path-glob runtime import: {rel_path}')
    return issues


def _collect_native_fnmatch_issues(
    root: Path,
    *,
    allowed_native_fnmatch_paths: FrozenSet[str],
    native_fnmatch_scan_roots: Sequence[str],
) -> List[str]:
    existing_allowed_paths, issues = collect_existing_allowlist_entries(
        root,
        allowed_native_fnmatch_paths,
        resolve_entry_path=_entry_path,
        missing_issue=_render_missing_allowlisted_fnmatch_path_issue,
    )
    actual = frozenset(_iter_native_fnmatch_paths(root, native_fnmatch_scan_roots))
    issues.extend(
        [
            f'native fnmatch used outside allowlist: {rel_path}'
            for rel_path in sorted(actual - existing_allowed_paths)
        ]
    )
    issues.extend(
        collect_stale_allowlist_issues(
            existing_allowed_paths,
            actual,
            fail_on_stale_allowlist=True,
            resolve_entry_path=_entry_path,
            stale_issue=_render_stale_allowlisted_fnmatch_path_issue,
        )
    )
    return issues


def _iter_native_fnmatch_paths(root: Path, scan_roots: Sequence[str]) -> Iterable[str]:
    found: Dict[str, None] = {}
    for rel_root in scan_roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=_SOURCE_SUFFIXES):
            rel_path = path.relative_to(root).as_posix()
            text = _read_repo_text(root, rel_path)
            if text is None or not _uses_native_fnmatch(text):
                continue
            found.setdefault(rel_path, None)
    return tuple(sorted(found))


def _entry_path(entry: str) -> str:
    return entry


def _render_missing_allowlisted_fnmatch_path_issue(rel_path: str) -> str:
    return f'allowlisted native fnmatch path not found: {rel_path}'


def _render_stale_allowlisted_fnmatch_path_issue(rel_path: str) -> str:
    return f'stale native fnmatch allowlist entry: {rel_path}'


def _read_repo_text(root: Path, rel_path: str) -> Optional[str]:
    path = root / rel_path
    if not path.is_file():
        return None
    try:
        return read_text(path, encoding='utf-8')
    except OSError:
        return None


def _uses_native_fnmatch(text: str) -> bool:
    return _FNMATCH_IMPORT_RE.search(text) is not None or _FNMATCH_CALL_RE.search(text) is not None

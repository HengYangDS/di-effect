"""Changed-scope guidance inspection helpers.

Responsibility: collect bare changed-scope command guidance from tracked text and execution surfaces.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection logic only; no CLI bootstrap or terminal report emission.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.paths.resolution import resolve_repo_input_path
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.checks.results import ScopedIssueResult

from ._guidance.policy import load_changed_scope_guidance_policy

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Changed-scope guidance'

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_check_hint() -> str:
    """Return the cached check hint derived from the canonical policy."""
    return _load_module_state().check_hint


def collect_changed_scope_guidance_check_result(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> ScopedIssueResult:
    """Collect one full changed-scope guidance check result."""
    state = _load_module_state()
    scope_paths, scope_notice = resolve_changed_scope_guidance_scope_paths(
        root,
        explicit_paths=explicit_paths,
        changed_only=changed_only,
        base=base,
        head=head,
        targets=state.targets,
    )
    issues: List[str] = []
    for path in scope_paths:
        issues.extend(
            _collect_path_issues(
                path,
                root,
                ignore_blocks=state.ignore_blocks,
                patterns=state.patterns,
            )
        )
    return ScopedIssueResult(
        scope_paths=scope_paths,
        issues=tuple(issues),
        scope_notice=scope_notice,
    )


def resolve_changed_scope_guidance_scope_paths(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    targets: Optional[Tuple[str, ...]] = None,
) -> Tuple[Tuple[Path, ...], Optional[str]]:
    """Resolve governed paths from explicit args, diff scope, or the full policy scope."""
    resolved_targets = _load_module_state().targets if targets is None else targets
    if explicit_paths:
        candidates = [resolve_repo_input_path(root, raw) for raw in explicit_paths]
        return _filter_scope_paths(root, candidates, targets=resolved_targets), None
    if not changed_only:
        return tuple(_iter_scope_paths(root, targets=resolved_targets)), None

    changed = git_changed_files(
        root,
        base,
        head,
        include_untracked=False,
    )
    if changed is None:
        return (
            tuple(_iter_scope_paths(root, targets=resolved_targets)),
            'unable to resolve git changed files; falling back to full changed-scope guidance scope',
        )
    candidates = [resolve_repo_input_path(root, rel) for rel in changed]
    return _filter_scope_paths(root, candidates, targets=resolved_targets), None


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ChangedScopeGuidanceModuleState:
    """One immutable changed-scope guidance module-state snapshot."""

    check_hint: str
    targets: Tuple[str, ...]
    ignore_blocks: Tuple[Tuple[str, str], ...]
    patterns: Tuple[Tuple[str, Pattern[str]], ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _ChangedScopeGuidanceModuleState:
    policy = load_changed_scope_guidance_policy()
    return _ChangedScopeGuidanceModuleState(
        check_hint=policy.guidance_hint,
        targets=policy.scan_targets,
        ignore_blocks=policy.ignore_blocks,
        patterns=policy.patterns,
    )


def _iter_scope_paths(root: Path, *, targets: Tuple[str, ...]) -> List[Path]:
    found: Dict[str, Path] = {}
    for pattern in targets:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = relative_posix_path_or_empty(root, path)
            if not rel:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _filter_scope_paths(
    root: Path,
    candidates: Sequence[Optional[Path]],
    *,
    targets: Tuple[str, ...],
) -> Tuple[Path, ...]:
    governed = {path.resolve() for path in _iter_scope_paths(root, targets=targets)}
    resolved: List[Path] = []
    seen = set()
    for candidate in candidates:
        if candidate is None:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if not candidate.is_file():
            continue
        if candidate not in governed:
            continue
        resolved.append(candidate)
    return tuple(resolved)


def _collect_path_issues(
    path: Path,
    root: Path,
    *,
    ignore_blocks: Tuple[Tuple[str, str], ...],
    patterns: Tuple[Tuple[str, Pattern[str]], ...],
) -> List[str]:
    rel = relative_posix_path_or_empty(root, path)
    if not rel:
        return []
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return []
    issues: List[str] = []
    active_ignore_end: Optional[str] = None
    for idx, line in enumerate(lines, start=1):
        active_ignore_end, skip_line = _update_ignore_state(
            line,
            active_ignore_end=active_ignore_end,
            ignore_blocks=ignore_blocks,
        )
        if skip_line:
            continue
        issues.extend(_collect_line_issues(rel, idx, line, patterns=patterns))
    return issues


def _update_ignore_state(
    line: str,
    *,
    active_ignore_end: Optional[str],
    ignore_blocks: Tuple[Tuple[str, str], ...],
) -> Tuple[Optional[str], bool]:
    if active_ignore_end is not None:
        if active_ignore_end in line:
            return None, True
        return active_ignore_end, True
    for start, end in ignore_blocks:
        if start not in line:
            continue
        if end in line:
            return None, True
        return end, True
    return None, False


def _collect_line_issues(
    rel: str,
    line_number: int,
    line: str,
    *,
    patterns: Tuple[Tuple[str, Pattern[str]], ...],
) -> List[str]:
    issues: List[str] = []
    for label, pattern in patterns:
        if pattern.search(line) is None:
            continue
        issues.append(f'{rel}:{line_number} publishes bare changed-scope guidance `{label}`')
    return issues

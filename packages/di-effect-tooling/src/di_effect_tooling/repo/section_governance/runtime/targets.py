"""Section-governance target resolution helpers.

Responsibility: resolve governed files and match them to the canonical policy profiles.
Usage: imported by the section-governance CLI and focused tests.
Boundary: filesystem reads and git listing only; no mutation, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.section_governance.model.candidates import CandidateFile
from di_effect_tooling.repo.section_governance.model.policy import Policy
from di_effect_tooling.repo.section_governance.model.rules import Profile

# ============================================================================
# Public API
# ============================================================================


def resolve_candidates(root: Path, args: object) -> Tuple[List[CandidateFile], bool]:
    """Resolve candidate files before policy filtering."""
    root_prefix = root.as_posix().rstrip('/')
    raw_paths = getattr(args, 'paths', None)
    if raw_paths:
        return _resolve_explicit_candidates(root, raw_paths, root_prefix=root_prefix), False

    changed_candidates, fallback_from_changed_only = _resolve_changed_only_candidates(root, args)
    if changed_candidates is not None:
        return changed_candidates, fallback_from_changed_only

    tracked_candidates = _resolve_tracked_candidates(root, root_prefix=root_prefix)
    if tracked_candidates is not None:
        return tracked_candidates, fallback_from_changed_only

    emit_check_notice(
        'Section governance',
        notice='unable to resolve tracked files from git; falling back to filesystem scan',
    )
    return _resolve_filesystem_candidates(root, root_prefix=root_prefix), fallback_from_changed_only


def filter_targets(candidates: Iterable[CandidateFile], policy: Policy) -> List[CandidateFile]:
    """Apply repository-wide policy target filtering."""
    filtered: List[CandidateFile] = []
    seen = set()
    for candidate in candidates:
        if candidate.rel_path in seen:
            continue
        seen.add(candidate.rel_path)
        if not candidate.path.is_file():
            continue
        if _is_markdown(candidate.rel_path, policy.markdown_suffixes):
            continue
        if policy.include_globs and not matches_any_path_glob(
            candidate.rel_path, policy.include_globs
        ):
            continue
        if policy.exclude_globs and matches_any_path_glob(candidate.rel_path, policy.exclude_globs):
            continue
        if not _is_probably_text(candidate.path):
            continue
        filtered.append(candidate)
    return sorted(filtered, key=lambda entry: entry.rel_path)


def resolve_profile(
    rel_path: str,
    policy: Policy,
    selected_profiles: Set[str],
) -> Optional[Profile]:
    """Resolve the best matching profile for one repository-relative path."""
    for profile in policy.profiles:
        key = profile.name.lower()
        if selected_profiles and key not in selected_profiles:
            continue
        if profile.matches(rel_path):
            return profile
    if selected_profiles:
        return None
    return policy.fallback_profile


def collect_exclusive_profile_issues(
    rel_paths: Iterable[str],
    policy: Policy,
    selected_profiles: Set[str],
) -> List[str]:
    """Return exclusive-profile closure issues for special governed surfaces."""
    issues: List[str] = []
    seen = set()
    for rel_path in sorted(rel_paths):
        if rel_path in seen:
            continue
        seen.add(rel_path)
        exclusive_profiles = _exclusive_profiles_for_path(
            rel_path,
            policy.profiles,
            selected_profiles,
        )
        if not exclusive_profiles:
            continue
        if len(exclusive_profiles) > 1:
            issues.append(
                f'{rel_path}: matches multiple exclusive section-governance profiles {_render_matching_profiles(exclusive_profiles)}'
            )
            continue
        profile = resolve_profile(rel_path, policy, selected_profiles)
        actual = None if profile is None else profile.name
        exclusive_profile = exclusive_profiles[0]
        if actual == exclusive_profile.name:
            continue
        issues.append(
            '{}: expected section-governance profile "{}" but resolved "{}"'.format(
                rel_path,
                exclusive_profile.name,
                actual or '<none>',
            )
        )
    return issues


def collect_missing_profile_file_issues(
    root: Path,
    policy: Policy,
    selected_profiles: Set[str],
) -> List[str]:
    """Return issues for explicit profile files that no longer exist."""
    issues: List[str] = []
    seen = set()
    for profile in policy.profiles:
        profile_key = profile.name.lower()
        if selected_profiles and profile_key not in selected_profiles:
            continue
        for raw_path in profile.files:
            rel_path = normalize_rel_path(raw_path).lstrip('/')
            if not rel_path or rel_path in seen:
                continue
            seen.add(rel_path)
            if (root / rel_path).is_file():
                continue
            issues.append(f'profile "{profile.name}" references missing explicit file: {rel_path}')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_from_abs_path(
    root: Path,
    path: Path,
    *,
    root_prefix: Optional[str] = None,
) -> Optional[CandidateFile]:
    if root_prefix is not None:
        path_token = path.as_posix()
        if path_token == root_prefix:
            return CandidateFile(path=path, rel_path='.')
        prefix = f'{root_prefix}/'
        if path_token.startswith(prefix):
            rel_path = normalize_rel_path(path_token[len(prefix) :])
            return CandidateFile(path=path, rel_path=rel_path or '.')
    try:
        rel_path = normalize_rel_path(path.relative_to(root).as_posix())
    except ValueError:
        return None
    return CandidateFile(path=path, rel_path=rel_path or '.')


def _exclusive_profiles_for_path(
    rel_path: str,
    profiles: Iterable[Profile],
    selected_profiles: Set[str],
) -> Tuple[Profile, ...]:
    rows: List[Profile] = []
    seen = set()
    for profile in profiles:
        key = profile.name.lower()
        if selected_profiles and key not in selected_profiles:
            continue
        if not profile.route_exclusive or not profile.matches(rel_path):
            continue
        if key in seen:
            continue
        seen.add(key)
        rows.append(profile)
    return tuple(rows)


def _render_matching_profiles(profiles: Tuple[Profile, ...]) -> str:
    return ', '.join(f'"{profile.name}"' for profile in profiles)


def _resolve_explicit_candidates(
    root: Path,
    raw_paths: Iterable[object],
    *,
    root_prefix: str,
) -> List[CandidateFile]:
    candidates: List[CandidateFile] = []
    for raw in raw_paths:
        path = Path(str(raw))
        if not path.is_absolute():
            path = root / path
        if not path.exists():
            continue
        entry = _candidate_from_abs_path(root, path, root_prefix=root_prefix)
        if entry is not None:
            candidates.append(entry)
    return candidates


def _resolve_changed_only_candidates(
    root: Path,
    args: object,
) -> Tuple[Optional[List[CandidateFile]], bool]:
    if not getattr(args, 'changed_only', False):
        return None, False
    changed = git_changed_files(root, getattr(args, 'base', None), getattr(args, 'head', None))
    if changed is not None:
        return [_candidate_from_rel_path(root, rel_path) for rel_path in changed], False
    emit_check_notice(
        'Section governance',
        notice='unable to resolve git changed files; falling back to tracked full scan',
    )
    return None, True


def _resolve_tracked_candidates(
    root: Path,
    *,
    root_prefix: str,
) -> Optional[List[CandidateFile]]:
    tracked = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    if tracked is None:
        return None
    return _collect_abs_candidates(root, tracked, root_prefix=root_prefix)


def _resolve_filesystem_candidates(
    root: Path,
    *,
    root_prefix: str,
) -> List[CandidateFile]:
    return _collect_abs_candidates(root, root.rglob('*'), root_prefix=root_prefix)


def _collect_abs_candidates(
    root: Path,
    paths: Iterable[Path],
    *,
    root_prefix: str,
) -> List[CandidateFile]:
    candidates: List[CandidateFile] = []
    for path in paths:
        entry = _candidate_from_abs_path(root, path, root_prefix=root_prefix)
        if entry is not None:
            candidates.append(entry)
    return candidates


def _candidate_from_rel_path(root: Path, rel_path: str) -> CandidateFile:
    normalized = normalize_rel_path(rel_path).lstrip('/')
    return CandidateFile(path=root / normalized, rel_path=normalized or '.')


def _is_probably_text(path: Path) -> bool:
    try:
        with path.open('rb') as handle:
            chunk = handle.read(4096)
    except OSError:
        return False
    return b'\0' not in chunk


def _is_markdown(path: str, markdown_suffixes: Tuple[str, ...]) -> bool:
    lowered = path.lower()
    return any(lowered.endswith(suffix) for suffix in markdown_suffixes)

"""Section-governance target resolution helpers.

Responsibility: resolve governed files and match them to the canonical policy profiles.
Usage: imported by the section-governance CLI and focused tests.
Boundary: filesystem reads and git listing only; no mutation, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.section_governance_registry_models import Policy
from di_effect_tooling.repo.section_governance_rule_models import Profile
from di_effect_tooling.repo.section_governance_target_models import CandidateFile

# ============================================================================
# Exports
# ============================================================================

__all__ = ['filter_targets', 'resolve_candidates', 'resolve_profile']

# ============================================================================
# Public API
# ============================================================================


def resolve_candidates(root: Path, args: object) -> Tuple[List[CandidateFile], bool]:
    """Resolve candidate files before policy filtering.

    Args:
        root (Path): Repository root used to normalize candidate paths.
        args (object): CLI-style namespace that may expose ``paths`` and git-diff options.

    Returns:
        Tuple[List[CandidateFile], bool]: Candidate files and a flag noting changed-only fallback.
    """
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
    """Apply repository-wide policy target filtering.

    Args:
        candidates (Iterable[CandidateFile]): Candidate files to filter.
        policy (Policy): Loaded section-governance policy.

    Returns:
        List[CandidateFile]: Stable sorted governed file targets.
    """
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
        if policy.include_globs and not _matches_any_glob(candidate.rel_path, policy.include_globs):
            continue
        if policy.exclude_globs and _matches_any_glob(candidate.rel_path, policy.exclude_globs):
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
    """Resolve the best matching profile for one repository-relative path.

    Args:
        rel_path (str): Repository-relative file path to evaluate.
        policy (Policy): Loaded section-governance policy.
        selected_profiles (Set[str]): Optional lower-cased profile allowlist.

    Returns:
        Optional[Profile]: Matching profile, fallback profile, or ``None`` when filtered out.
    """
    for profile in policy.profiles:
        key = profile.name.lower()
        if selected_profiles and key not in selected_profiles:
            continue
        if profile.matches(rel_path):
            return profile
    if selected_profiles:
        return None
    return policy.fallback_profile


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_from_abs_path(
    root: Path,
    path: Path,
    *,
    root_prefix: Optional[str] = None,
) -> Optional[CandidateFile]:
    """Return one normalized candidate entry from an absolute path.

    Args:
        root (Path): Repository root used for normalization.
        path (Path): Absolute file or directory path to normalize.
        root_prefix (Optional[str]): Optional normalized repo-root prefix for fast matching.

    Returns:
        Optional[CandidateFile]: Candidate entry, or ``None`` when the path is outside ``root``.
    """
    if root_prefix is not None:
        path_token = path.as_posix()
        if path_token == root_prefix:
            return CandidateFile(path=path, rel_path='.')
        prefix = '{0}/'.format(root_prefix)
        if path_token.startswith(prefix):
            rel_path = normalize_rel_path(path_token[len(prefix) :])
            return CandidateFile(path=path, rel_path=rel_path or '.')
    try:
        rel_path = normalize_rel_path(path.relative_to(root).as_posix())
    except ValueError:
        return None
    return CandidateFile(path=path, rel_path=rel_path or '.')


def _resolve_explicit_candidates(
    root: Path,
    raw_paths: Iterable[object],
    *,
    root_prefix: str,
) -> List[CandidateFile]:
    """Resolve CLI-provided paths into normalized candidate entries.

    Args:
        root (Path): Repository root used for normalization.
        raw_paths (Iterable[object]): CLI-provided path values.
        root_prefix (str): Normalized repo-root prefix for fast absolute-path matching.

    Returns:
        List[CandidateFile]: Normalized explicit candidate entries.
    """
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
    """Resolve git-diff candidates when changed-only mode is enabled.

    Args:
        root (Path): Repository root used to resolve changed paths.
        args (object): CLI-style namespace with ``changed_only``, ``base``, and ``head`` fields.

    Returns:
        Tuple[Optional[List[CandidateFile]], bool]: Changed candidates when available and whether
            the command had to fall back from changed-only mode.
    """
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
    """Resolve candidates from git-tracked repository files.

    Args:
        root (Path): Repository root used to list tracked files.
        root_prefix (str): Normalized repo-root prefix for absolute-path matching.

    Returns:
        Optional[List[CandidateFile]]: Tracked candidates, or ``None`` when git listing fails.
    """
    tracked = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    if tracked is None:
        return None
    return _collect_abs_candidates(root, tracked, root_prefix=root_prefix)


def _resolve_filesystem_candidates(
    root: Path,
    *,
    root_prefix: str,
) -> List[CandidateFile]:
    """Resolve candidates by scanning the repository filesystem.

    Args:
        root (Path): Repository root to scan.
        root_prefix (str): Normalized repo-root prefix for absolute-path matching.

    Returns:
        List[CandidateFile]: Candidate entries discovered from the filesystem walk.
    """
    return _collect_abs_candidates(root, root.rglob('*'), root_prefix=root_prefix)


def _collect_abs_candidates(
    root: Path,
    paths: Iterable[Path],
    *,
    root_prefix: str,
) -> List[CandidateFile]:
    """Collect normalized candidates from absolute paths.

    Args:
        root (Path): Repository root used for normalization.
        paths (Iterable[Path]): Absolute paths to inspect.
        root_prefix (str): Normalized repo-root prefix for absolute-path matching.

    Returns:
        List[CandidateFile]: Normalized candidate entries derived from ``paths``.
    """
    candidates: List[CandidateFile] = []
    for path in paths:
        entry = _candidate_from_abs_path(root, path, root_prefix=root_prefix)
        if entry is not None:
            candidates.append(entry)
    return candidates


def _candidate_from_rel_path(root: Path, rel_path: str) -> CandidateFile:
    """Return one normalized candidate entry from a repo-relative token.

    Args:
        root (Path): Repository root used to build the absolute path.
        rel_path (str): Repository-relative path token from git output.

    Returns:
        CandidateFile: Normalized candidate entry for the repo-relative path.
    """
    normalized = normalize_rel_path(rel_path).lstrip('/')
    return CandidateFile(path=root / normalized, rel_path=normalized or '.')


def _is_probably_text(path: Path) -> bool:
    """Return whether a file appears to be text.

    Args:
        path (Path): File path to sample.

    Returns:
        bool: True when the sampled bytes do not look binary.
    """
    try:
        with path.open('rb') as handle:
            chunk = handle.read(4096)
    except OSError:
        return False
    return b'\0' not in chunk


def _matches_any_glob(path: str, globs: Tuple[str, ...]) -> bool:
    """Return whether one path matches any provided glob.

    Args:
        path (str): Repository-relative path to test.
        globs (Tuple[str, ...]): Glob patterns to evaluate.

    Returns:
        bool: True when any glob matches the path.
    """
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in globs)


def _is_markdown(path: str, markdown_suffixes: Tuple[str, ...]) -> bool:
    """Return whether one path is markdown by suffix.

    Args:
        path (str): Repository-relative path to evaluate.
        markdown_suffixes (Tuple[str, ...]): Lower-cased markdown suffixes from policy.

    Returns:
        bool: True when ``path`` ends with a known markdown suffix.
    """
    lowered = path.lower()
    return any(lowered.endswith(suffix) for suffix in markdown_suffixes)

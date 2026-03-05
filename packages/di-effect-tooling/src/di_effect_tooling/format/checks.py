"""Format selection audit helpers.

Responsibility: Audit repo files for format selection policy violations.
Usage: Call collect_* helpers in policy checks and reports.
Boundary: Reads filesystem only; no file mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.format.policy import DISALLOWED_JSON
from di_effect_tooling.format.policy import EXT_ALLOWLIST
from di_effect_tooling.format.policy import is_extension_allowed
from di_effect_tooling.format.policy import is_json_allowed
from di_effect_tooling.git.commands import git_ls_files

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_extension_violations',
    'collect_extension_violations_scoped',
    'collect_json_allowlist_violations',
    'collect_json_allowlist_violations_scoped',
    'collect_json_violations',
    'collect_json_violations_scoped',
]

# ============================================================================
# Public API
# ============================================================================


def collect_extension_violations(root: Path) -> List[Tuple[str, str]]:
    """Collect extension violations under the repo root.

    Args:
        root (Path): Repository root.

    Returns:
        List[Tuple[str, str]]: List of (relative path, extension) violations.
    """
    return collect_extension_violations_scoped(root)


def collect_extension_violations_scoped(
    root: Path, scope_paths: Optional[Sequence[str]] = None
) -> List[Tuple[str, str]]:
    """Collect extension violations under the repo root (optionally scoped).

    Args:
        root (Path): Repository root path.
        scope_paths (Optional[Sequence[str]]): Optional scoped relative paths.

    Returns:
        List[Tuple[str, str]]: List of (relative path, extension) violations.
    """
    violations: List[Tuple[str, str]] = []
    for path in _iter_candidates(root, scope_paths):
        if not path.exists():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        ext = path.suffix.lower()
        if ext not in EXT_ALLOWLIST:
            continue
        if not is_extension_allowed(rel, ext):
            violations.append((rel, ext))
    return violations


def collect_json_allowlist_violations(root: Path) -> List[str]:
    """Collect JSON allowlist violations under the repo root.

    Args:
        root (Path): Repository root.

    Returns:
        List[str]: List of relative JSON paths that are not allowlisted.
    """
    return collect_json_allowlist_violations_scoped(root)


def collect_json_allowlist_violations_scoped(
    root: Path, scope_paths: Optional[Sequence[str]] = None
) -> List[str]:
    """Collect JSON allowlist violations (optionally scoped).

    Args:
        root (Path): Repository root path.
        scope_paths (Optional[Sequence[str]]): Optional scoped relative paths.

    Returns:
        List[str]: Relative JSON paths that are not allowlisted.
    """
    json_paths = _iter_json_candidates(root, scope_paths)
    violations: List[str] = []
    for path in json_paths:
        if not path.exists():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in DISALLOWED_JSON:
            continue
        if not is_json_allowed(rel):
            violations.append(rel)
    return violations


def collect_json_violations(root: Path) -> List[Tuple[str, str]]:
    """Collect JSON violations that exist on disk.

    Args:
        root (Path): Repository root.

    Returns:
        List[Tuple[str, str]]: List of (relative path, violation reason).
    """
    return collect_json_violations_scoped(root)


def collect_json_violations_scoped(
    root: Path, scope_paths: Optional[Sequence[str]] = None
) -> List[Tuple[str, str]]:
    """Collect disallowed JSON violations (optionally scoped).

    Args:
        root (Path): Repository root path.
        scope_paths (Optional[Sequence[str]]): Optional scoped relative paths.

    Returns:
        List[Tuple[str, str]]: List of (relative path, violation reason) pairs.
    """
    scope = set(_normalize_scope_paths(scope_paths))
    pairs: List[Tuple[str, str]] = []
    for rel, reason in DISALLOWED_JSON.items():
        if scope and rel not in scope:
            continue
        if (root / rel).exists():
            pairs.append((rel, reason))
    return pairs


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_candidates(root: Path, scope_paths: Optional[Sequence[str]] = None) -> Iterable[Path]:
    """Iterate candidate paths for extension checks (optionally scoped).

    Args:
        root (Path): Repo root path.
        scope_paths (Optional[Sequence[str]]): Optional scoped relative paths.

    Returns:
        Iterable[Path]: Candidate file paths.
    """
    suffixes = tuple(EXT_ALLOWLIST)
    if scope_paths:
        normalized = _normalize_scope_paths(scope_paths)
        candidates: List[Path] = []
        for rel in normalized:
            if not any(rel.endswith(suffix) for suffix in suffixes):
                continue
            candidates.append(root / rel)
        return candidates
    pathspecs = [f'*{suffix}' for suffix in suffixes]
    return git_ls_files(root, pathspecs, include_untracked=True, suffixes=suffixes) or []


def _iter_json_candidates(root: Path, scope_paths: Optional[Sequence[str]] = None) -> List[Path]:
    """Return JSON candidate paths for allowlist checks.

    Args:
        root (Path): Repository root path.
        scope_paths (Optional[Sequence[str]]): Optional scoped relative paths.

    Returns:
        List[Path]: Candidate JSON paths.
    """
    if scope_paths:
        return [root / rel for rel in _normalize_scope_paths(scope_paths) if rel.endswith('.json')]
    return (
        git_ls_files(
            root,
            ['*.json'],
            include_untracked=True,
            suffixes=('.json',),
        )
        or []
    )


def _normalize_scope_paths(paths: Optional[Sequence[str]]) -> List[str]:
    """Normalize scoped path inputs.

    Args:
        paths (Optional[Sequence[str]]): Raw scoped path inputs.

    Returns:
        List[str]: Normalized scoped relative paths.
    """
    if not paths:
        return []
    normalized: List[str] = []
    seen = set()
    for raw in paths:
        rel = raw.replace('\\', '/').strip()
        if rel.startswith('./'):
            rel = rel[2:]
        if not rel or rel in seen:
            continue
        seen.add(rel)
        normalized.append(rel)
    return normalized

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
    'collect_json_allowlist_violations',
    'collect_json_violations',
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
    violations: List[Tuple[str, str]] = []
    for path in _iter_candidates(root):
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
    json_paths = (
        git_ls_files(
            root,
            ['*.json'],
            include_untracked=True,
            suffixes=('.json',),
        )
        or []
    )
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
    return [(rel, reason) for rel, reason in DISALLOWED_JSON.items() if (root / rel).exists()]


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_candidates(root: Path) -> Iterable[Path]:
    """Iterate candidate paths for extension checks.

    Args:
        root (Path): Repo root path.

    Returns:
        Iterable[Path]: Candidate file paths.

    Notes:
        Private helper.
    """
    suffixes = tuple(EXT_ALLOWLIST)
    pathspecs = [f'*{suffix}' for suffix in suffixes]
    return git_ls_files(root, pathspecs, include_untracked=True, suffixes=suffixes) or []

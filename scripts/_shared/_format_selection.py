"""Shared format selection helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_cli.format_selection import DISALLOWED_JSON
from di_effect_cli.format_selection import EXT_ALLOWLIST
from di_effect_cli.format_selection import is_extension_allowed
from di_effect_cli.format_selection import is_json_allowed
from scripts._shared._git_utils import git_ls_files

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
    violations: List[Tuple[str, str]] = []
    for path in _iter_candidates(root):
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
    return [(rel, reason) for rel, reason in DISALLOWED_JSON.items() if (root / rel).exists()]


# ============================================================================
# Helpers
# ============================================================================


def _iter_candidates(root: Path) -> Iterable[Path]:
    suffixes = tuple(EXT_ALLOWLIST)
    pathspecs = [f'*{suffix}' for suffix in suffixes]
    return git_ls_files(root, pathspecs, include_untracked=True, suffixes=suffixes) or []

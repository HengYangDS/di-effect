"""Shared allowlist-state helpers for repository policy checks.

Responsibility: validate allowlist entry paths and derive stale-entry issues.
Usage: import from governed policy check surfaces with repo-relative allowlist entries.
Boundary: allowlist state only; no scan ownership or terminal reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import FrozenSet
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def collect_existing_allowlist_entries(
    root: Path,
    entries: Iterable[str],
    *,
    resolve_entry_path: Callable[[str], str],
    missing_issue: Callable[[str], str],
) -> Tuple[FrozenSet[str], List[str]]:
    """Return existing allowlist entries and issues for missing repo-relative paths."""
    existing = []
    issues: List[str] = []
    for entry in sorted(set(entries)):
        rel_path = _resolved_entry_path(entry, resolve_entry_path)
        if rel_path and (root / rel_path).is_file():
            existing.append(entry)
            continue
        issues.append(missing_issue(entry))
    return frozenset(existing), issues


def collect_stale_allowlist_issues(
    allowlisted_entries: Iterable[str],
    observed_entries: Iterable[str],
    *,
    fail_on_stale_allowlist: bool,
    resolve_entry_path: Callable[[str], str],
    stale_issue: Callable[[str], str],
    scope_paths: Optional[Iterable[str]] = None,
) -> List[str]:
    """Return stale allowlist issues from observed entry state and optional scope paths."""
    if not fail_on_stale_allowlist:
        return []
    observed = frozenset(observed_entries)
    scoped_paths = None if scope_paths is None else frozenset(scope_paths)
    issues: List[str] = []
    for entry in sorted(set(allowlisted_entries)):
        if entry in observed:
            continue
        if (
            scoped_paths is not None
            and _resolved_entry_path(entry, resolve_entry_path) not in scoped_paths
        ):
            continue
        issues.append(stale_issue(entry))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _resolved_entry_path(entry: str, resolver: Callable[[str], str]) -> str:
    return str(resolver(entry) or '').strip()

"""Format-selection policy audit helpers.

Responsibility: audit repository files for format-policy violations.
Usage: call collection helpers from checks, reports, and maintenance workflows.
Boundary: repository file discovery only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.git.commands.files import git_ls_files

from . import selection
from . import state

# ============================================================================
# Public API
# ============================================================================


def collect_extension_violations(
    root: Path, scope_paths: Sequence[str] | None = None
) -> list[tuple[str, str]]:
    """Collect extension violations under the repo root (optionally scoped)."""
    violations: list[tuple[str, str]] = []
    for path in _iter_candidates(root, scope_paths):
        if not path.exists():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        ext = path.suffix.lower()
        if ext not in state.EXT_ALLOWLIST:
            continue
        if not selection.is_extension_allowed(rel, ext):
            violations.append((rel, ext))
    return violations


def collect_disallowed_file_violations(
    root: Path, scope_paths: Sequence[str] | None = None
) -> list[tuple[str, str]]:
    """Collect exact path format violations (optionally scoped)."""
    scope = set(_normalize_scope_paths(scope_paths))
    pairs: list[tuple[str, str]] = []
    for rel, reason in state.DISALLOWED_FILES.items():
        if scope and rel not in scope:
            continue
        if (root / rel).exists():
            pairs.append((rel, reason))
    return pairs


def collect_json_allowlist_violations(
    root: Path, scope_paths: Sequence[str] | None = None
) -> list[str]:
    """Collect JSON allowlist violations (optionally scoped)."""
    json_paths = _iter_json_candidates(root, scope_paths)
    violations: list[str] = []
    for path in json_paths:
        if not path.exists():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in state.DISALLOWED_JSON:
            continue
        if not selection.is_json_allowed(rel):
            violations.append(rel)
    return violations


def collect_json_violations(
    root: Path, scope_paths: Sequence[str] | None = None
) -> list[tuple[str, str]]:
    """Collect disallowed JSON violations (optionally scoped)."""
    scope = set(_normalize_scope_paths(scope_paths))
    pairs: list[tuple[str, str]] = []
    for rel, reason in state.DISALLOWED_JSON.items():
        if scope and rel not in scope:
            continue
        if (root / rel).exists():
            pairs.append((rel, reason))
    return pairs


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_candidates(root: Path, scope_paths: Sequence[str] | None = None) -> Iterable[Path]:
    suffixes = tuple(state.EXT_ALLOWLIST)
    if scope_paths:
        normalized = _normalize_scope_paths(scope_paths)
        candidates: list[Path] = []
        for rel in normalized:
            if not any(rel.endswith(suffix) for suffix in suffixes):
                continue
            candidates.append(root / rel)
        return candidates
    pathspecs = [f'*{suffix}' for suffix in suffixes]
    return git_ls_files(root, pathspecs, include_untracked=True, suffixes=suffixes) or []


def _iter_json_candidates(root: Path, scope_paths: Sequence[str] | None = None) -> list[Path]:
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


def _normalize_scope_paths(paths: Sequence[str] | None) -> list[str]:
    if not paths:
        return []
    normalized: list[str] = []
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

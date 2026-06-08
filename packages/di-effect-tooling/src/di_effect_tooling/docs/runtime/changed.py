"""Changed Markdown target collection helpers.

Responsibility: Normalize changed-file markdown target selection for doc runners.
Usage: Call collect_changed_markdown_targets from markdown-aware documentation workflows.
Boundary: Path filtering only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.docs.runtime.paths import is_ssot_doc_path
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Definition Bindings
# ============================================================================

_PathFilter = Callable[[Path, str], bool]

# ============================================================================
# Public API
# ============================================================================


def collect_changed_markdown_targets(
    changed_files: Iterable[str],
    *,
    root: Path,
    include_ssot: bool,
    roots: Sequence[Path] | None = None,
    include_path: _PathFilter | None = None,
) -> list[Path]:
    """Collect changed markdown files under optional roots."""
    root_filters = _normalize_roots(root, roots)
    selected = []
    seen = set()
    for rel in changed_files:
        if not rel:
            continue
        rel_norm = normalize_slash_path(rel)
        if not rel_norm.lower().endswith('.md'):
            continue
        if not include_ssot and is_ssot_doc_path(rel_norm):
            continue
        path = (root / rel_norm).resolve()
        if not path.is_file():
            continue
        if root_filters and not _is_under_any(path, root_filters):
            continue
        if include_path is not None and not include_path(path, rel_norm):
            continue
        if path in seen:
            continue
        seen.add(path)
        selected.append(path)
    return sorted(selected)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_roots(root: Path, roots: Sequence[Path] | None) -> list[Path]:
    if not roots:
        return []
    normalized = []
    for item in roots:
        candidate = item if item.is_absolute() else (root / item)
        normalized.append(candidate.resolve())
    return normalized


def _is_under_any(path: Path, roots: Sequence[Path]) -> bool:
    for candidate in roots:
        try:
            path.relative_to(candidate)
            return True
        except ValueError:
            continue
    return False

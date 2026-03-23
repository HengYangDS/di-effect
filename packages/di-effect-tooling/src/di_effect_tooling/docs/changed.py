"""Changed Markdown target collection helpers.

Responsibility: Normalize changed-file markdown target selection for doc runners.
Usage: Call collect_changed_markdown_targets from markdown-aware scripts.
Boundary: Path filtering only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = ['collect_changed_markdown_targets']

# ============================================================================
# Types and Constants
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
    roots: Optional[Sequence[Path]] = None,
    include_path: Optional[_PathFilter] = None,
) -> List[Path]:
    """Collect changed markdown files under optional roots.

    Args:
        changed_files (Iterable[str]): Relative changed paths.
        root (Path): Repository root.
        include_ssot (bool): Whether docs/ssot paths are allowed.
        roots (Optional[Sequence[Path]]): Optional path roots to constrain results.
        include_path (Optional[_PathFilter]): Optional callback for additional filtering.

    Returns:
        List[Path]: Sorted unique markdown file paths.
    """
    root_filters = _normalize_roots(root, roots)
    selected = []
    seen = set()
    for rel in changed_files:
        if not rel:
            continue
        rel_norm = normalize_slash_path(rel)
        if not rel_norm.lower().endswith('.md'):
            continue
        _SSOT_DOMAIN_PREFIXES = ('docs/architecture/', 'docs/guides/', 'docs/adr/', 'docs/dec/', 'docs/planning/')
        if not include_ssot and rel_norm.startswith(_SSOT_DOMAIN_PREFIXES):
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


def _normalize_roots(root: Path, roots: Optional[Sequence[Path]]) -> List[Path]:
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

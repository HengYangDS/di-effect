"""Docs auto-optimization scope resolution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_tooling.git.commands.changes import git_changed_files

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_SCOPE = (Path('README.md'), Path('docs'), Path('examples'))

# ============================================================================
# Public API
# ============================================================================


def resolve_scope(
    *,
    root: Path,
    explicit_paths: Sequence[Path],
    base: Optional[str],
    head: Optional[str],
    fallback_full_scope: bool,
) -> Optional[List[Path]]:
    """Resolve the Markdown files selected for auto optimization."""
    if explicit_paths:
        return _collect_markdown_files(root, explicit_paths)
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    scoped = _dedupe_existing_markdown(root, (Path(item) for item in changed))
    if scoped:
        return scoped
    if not fallback_full_scope:
        return []
    return _collect_markdown_files(root, _DEFAULT_SCOPE)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_markdown_files(root: Path, paths: Iterable[Path]) -> List[Path]:
    selected: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        path = raw if raw.is_absolute() else root / raw
        candidates = (
            [path] if path.is_file() else sorted(path.rglob('*.md')) if path.is_dir() else []
        )
        for candidate in candidates:
            if candidate.suffix.lower() != '.md' or not candidate.is_file():
                continue
            if candidate in seen:
                continue
            seen.add(candidate)
            selected.append(candidate)
    return sorted(selected, key=lambda item: item.relative_to(root).as_posix())


def _dedupe_existing_markdown(root: Path, rel_paths: Iterable[Path]) -> List[Path]:
    selected: List[Path] = []
    seen: Set[Path] = set()
    for rel in rel_paths:
        if rel.suffix.lower() != '.md':
            continue
        path = rel if rel.is_absolute() else root / rel
        if not path.is_file() or path in seen:
            continue
        seen.add(path)
        selected.append(path)
    return selected

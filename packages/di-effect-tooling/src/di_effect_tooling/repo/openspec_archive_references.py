"""Reference-rewrite helpers for canonical OpenSpec archive content.

Responsibility: detect and normalize legacy archive-local path residue in markdown artifacts.
Usage: imported by archive maintenance flows that rewrite canonical archive references.
Boundary: pure archive-markdown normalization plus read-only scans; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Match
from typing import Tuple

from di_effect_tooling.repo._openspec_archive_common import LEGACY_ACTIVE_CHANGE_RE
from di_effect_tooling.repo._openspec_archive_common import LEGACY_ACTIVE_CHANGE_ROOT_RE
from di_effect_tooling.repo._openspec_archive_common import LEGACY_TEXT_REPLACEMENTS
from di_effect_tooling.repo._openspec_archive_common import SPEC_DELTA_DIRECT_RE
from di_effect_tooling.repo._openspec_archive_common import SPEC_DELTA_SUPERSEDES_RE
from di_effect_tooling.repo._openspec_archive_common import _resolve_change_reference
from di_effect_tooling.repo.openspec_archive_inventory import ArchiveSnapshot

# ============================================================================
# Exports
# ============================================================================

__all__ = ['plan_archive_reference_sync']

# ============================================================================
# Types and Constants
# ============================================================================

# Matches inline markdown links or images that still point to repo-root surfaces using the
# active-change relative depth after the file has already moved into archive/.
_ARCHIVED_REPO_RELATIVE_LINK_RE = re.compile(
    r'(?P<prefix>!?\[[^\]]*\]\()(?P<target>(?:\.\./){3}(?!\.\./)[^)\s]+)(?P<suffix>\))'
)

# ============================================================================
# Public API
# ============================================================================


def plan_archive_reference_sync(snapshot: ArchiveSnapshot) -> List[Dict[str, str]]:
    """Return plans for archive markdown files that still contain legacy path residue.

    Args:
        snapshot (ArchiveSnapshot): Preloaded archive inventory snapshot.

    Returns:
        List[Dict[str, str]]: Planned archive markdown rewrites.
    """
    plans: List[Dict[str, str]] = []
    for change_dir in snapshot.change_dirs:
        for path in change_dir.markdown_files:
            text = snapshot.text_for(path)
            normalized = _normalize_archive_markdown(
                text, root=snapshot.repo_root, source_path=path
            )
            if normalized == text:
                continue
            plans.append({'path': path.as_posix(), 'content': normalized})
    return plans


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_archive_markdown(text: str, *, root: Path, source_path: Path) -> str:
    """Return archive markdown with current canonical OpenSpec and DEC paths.

    Args:
        text (str): Archive markdown content to normalize.
        root (Path): Repository root used to resolve current change folders.
        source_path (Path): Archived markdown file being normalized.

    Returns:
        str: Normalized archive markdown content.
    """
    normalized = str(text or '')
    for source, target in LEGACY_TEXT_REPLACEMENTS:
        normalized = normalized.replace(source, target)
    normalized = LEGACY_ACTIVE_CHANGE_RE.sub(
        lambda match: _resolve_change_reference(root, str(match.group('slug'))),
        normalized,
    )
    normalized = LEGACY_ACTIVE_CHANGE_ROOT_RE.sub('openspec/changes/<slug>/', normalized)
    normalized = _rewrite_archived_repo_relative_links(
        normalized, root=root, source_path=source_path
    )
    return _dedupe_archive_spec_delta_lines(normalized)


def _rewrite_archived_repo_relative_links(text: str, *, root: Path, source_path: Path) -> str:
    """Return archive markdown with repo-root relative links adjusted for archive depth.

    Args:
        text (str): Archive markdown content to normalize.
        root (Path): Repository root used to validate rewritten targets.
        source_path (Path): Archived markdown file being normalized.

    Returns:
        str: Markdown text with archived repo-root relative links rewritten.
    """

    def _rewrite(match: Match[str]) -> str:
        target = str(match.group('target'))
        target_path, target_suffix = _split_link_target(target)
        current_target = _resolve_link_target(source_path=source_path, target=target_path)
        if _path_exists_within_root(current_target, root=root):
            return str(match.group(0))
        rewritten_path = '../../../../{0}'.format(target_path[len('../../../') :])
        rewritten_target = _resolve_link_target(source_path=source_path, target=rewritten_path)
        if not _path_exists_within_root(rewritten_target, root=root):
            return str(match.group(0))
        return '{0}{1}{2}{3}'.format(
            str(match.group('prefix')),
            rewritten_path,
            target_suffix,
            str(match.group('suffix')),
        )

    return _ARCHIVED_REPO_RELATIVE_LINK_RE.sub(_rewrite, str(text or ''))


def _split_link_target(target: str) -> Tuple[str, str]:
    """Split a markdown link target into path and optional query/fragment suffix.

    Args:
        target (str): Markdown link target that may include a fragment or query string.

    Returns:
        Tuple[str, str]: Path-only target plus any trailing fragment or query suffix.
    """
    path = str(target or '')
    suffix = ''
    for marker in ('#', '?'):
        if marker not in path:
            continue
        head, tail = path.split(marker, 1)
        path = head
        suffix = '{0}{1}'.format(marker, tail)
        break
    return path, suffix


def _resolve_link_target(*, source_path: Path, target: str) -> Path:
    """Resolve a markdown target relative to one archived markdown file.

    Args:
        source_path (Path): Archived markdown file whose parent anchors relative resolution.
        target (str): Relative markdown link target to resolve.

    Returns:
        Path: Absolute candidate path for the resolved target.
    """
    return (source_path.parent / Path(target)).resolve(strict=False)


def _path_exists_within_root(path: Path, *, root: Path) -> bool:
    """Return whether one resolved path exists within the current repository root.

    Args:
        path (Path): Resolved candidate path to validate.
        root (Path): Repository root that bounds valid archived link targets.

    Returns:
        bool: True when the path stays within the root and exists on disk.
    """
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return False
    return path.exists()


def _dedupe_archive_spec_delta_lines(text: str) -> str:
    """Return archive markdown with duplicate Spec Delta items removed.

    Args:
        text (str): Archive markdown content to normalize.

    Returns:
        str: Markdown text with redundant Spec Delta bullets removed.
    """
    lines = str(text or '').splitlines()
    if not lines:
        return str(text or '')
    normalized_lines: List[str] = []
    in_spec_delta = False
    seen_direct_paths = set()
    seen_items = set()
    for line in lines:
        stripped = line.strip()
        if stripped == '## Spec Delta':
            in_spec_delta = True
            seen_direct_paths = set()
            seen_items = set()
            normalized_lines.append(line)
            continue
        if in_spec_delta and line.startswith('## ') and stripped != '## Spec Delta':
            in_spec_delta = False
        if not in_spec_delta:
            normalized_lines.append(line)
            continue
        direct_match = SPEC_DELTA_DIRECT_RE.match(line)
        if direct_match is not None:
            path = str(direct_match.group('path'))
            key = ('path', path)
            if key in seen_items:
                continue
            seen_items.add(key)
            seen_direct_paths.add(path)
            normalized_lines.append(line)
            continue
        supersedes_match = SPEC_DELTA_SUPERSEDES_RE.match(line)
        if supersedes_match is not None:
            path = str(supersedes_match.group('path'))
            key = ('supersedes', path)
            if path in seen_direct_paths or key in seen_items:
                continue
            seen_items.add(key)
            normalized_lines.append(line)
            continue
        normalized_lines.append(line)
    suffix = '\n' if str(text or '').endswith('\n') else ''
    return '\n'.join(normalized_lines) + suffix

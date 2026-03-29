"""Reference-rewrite helpers for canonical OpenSpec archive content.

Responsibility: detect and normalize legacy archive-local path residue in markdown artifacts.
Usage: imported by archive maintenance flows that rewrite canonical archive references.
Boundary: pure archive-markdown normalization plus read-only scans; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo._openspec_archive_common import LEGACY_ACTIVE_CHANGE_RE
from di_effect_tooling.repo._openspec_archive_common import LEGACY_ACTIVE_CHANGE_ROOT_RE
from di_effect_tooling.repo._openspec_archive_common import LEGACY_TEXT_REPLACEMENTS
from di_effect_tooling.repo._openspec_archive_common import SPEC_DELTA_DIRECT_RE
from di_effect_tooling.repo._openspec_archive_common import SPEC_DELTA_SUPERSEDES_RE
from di_effect_tooling.repo._openspec_archive_common import _repo_root_from_archive_root
from di_effect_tooling.repo._openspec_archive_common import _resolve_change_reference
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_change_dirs

# ============================================================================
# Exports
# ============================================================================

__all__ = ['plan_archive_reference_sync']

# ============================================================================
# Public API
# ============================================================================


def plan_archive_reference_sync(archive_root: Path) -> List[Dict[str, str]]:
    """Return plans for archive markdown files that still contain legacy path residue.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Dict[str, str]]: Planned archive markdown rewrites.
    """
    root = _repo_root_from_archive_root(archive_root)
    plans: List[Dict[str, str]] = []
    for folder in collect_archive_change_dirs(archive_root):
        for path in sorted(folder.rglob('*.md')):
            if not path.is_file():
                continue
            text = read_text(path, encoding='utf-8-sig', errors='replace')
            normalized = _normalize_archive_markdown(text, root=root)
            if normalized == text:
                continue
            plans.append({'path': path.as_posix(), 'content': normalized})
    return plans


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_archive_markdown(text: str, *, root: Path) -> str:
    """Return archive markdown with current canonical OpenSpec and DEC paths.

    Args:
        text (str): Archive markdown content to normalize.
        root (Path): Repository root used to resolve current change folders.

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
    return _dedupe_archive_spec_delta_lines(normalized)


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

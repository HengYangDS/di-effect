"""Rename helpers for noncanonical OpenSpec archive directories.

Responsibility: infer canonical archive folder names and apply safe renames.
Usage: imported by archive cleanup flows that normalize root-level archive directories.
Boundary: mutates archive directories and archive-local markdown references only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo._openspec_archive_common import CANONICAL_ARCHIVE_DIR_RE
from di_effect_tooling.repo._openspec_archive_common import METADATA_CREATED_RE
from di_effect_tooling.repo._openspec_archive_common import NONCANONICAL_LEADING_COMPACT_DATE_RE
from di_effect_tooling.repo._openspec_archive_common import NONCANONICAL_TRAILING_COMPACT_DATE_RE
from di_effect_tooling.repo._openspec_archive_common import NONCANONICAL_TRAILING_DASH_DATE_RE
from di_effect_tooling.repo._openspec_archive_common import _frontmatter_created_date
from di_effect_tooling.repo.openspec_archive_inventory import ArchiveChangeDir
from di_effect_tooling.repo.openspec_archive_inventory import ArchiveSnapshot

# ============================================================================
# Exports
# ============================================================================

__all__ = ['apply_noncanonical_archive_renames', 'plan_noncanonical_archive_renames']

# ============================================================================
# Public API
# ============================================================================


def plan_noncanonical_archive_renames(snapshot: ArchiveSnapshot) -> List[Dict[str, str]]:
    """Return rename plans for archive directories that do not use canonical names.

    Args:
        snapshot (ArchiveSnapshot): Preloaded archive inventory snapshot.

    Returns:
        List[Dict[str, str]]: Planned archive directory renames or unresolved notes.
    """
    plans: List[Dict[str, str]] = []
    for folder in snapshot.noncanonical_change_dirs:
        target_name = _infer_canonical_archive_dir_name(snapshot, folder)
        if not target_name:
            plans.append(
                {'mode': 'unresolved', 'source_dir': folder.path.as_posix(), 'target_dir': ''}
            )
            continue
        target_dir = folder.path.parent / target_name
        if target_dir.exists():
            plans.append(
                {
                    'mode': 'target-exists',
                    'source_dir': folder.path.as_posix(),
                    'target_dir': target_dir.as_posix(),
                }
            )
            continue
        plans.append(
            {
                'mode': 'rename',
                'source_dir': folder.path.as_posix(),
                'target_dir': target_dir.as_posix(),
            }
        )
    return plans


def apply_noncanonical_archive_renames(plans: List[Dict[str, str]]) -> List[str]:
    """Apply archive directory rename plans.

    Args:
        plans (List[Dict[str, str]]): Planned archive directory renames.

    Returns:
        List[str]: Action log entries describing rename outcomes.
    """
    actions: List[str] = []
    for plan in plans:
        source_dir = Path(plan['source_dir'])
        target_raw = str(plan.get('target_dir', '') or '')
        target_dir = Path(target_raw) if target_raw else None
        mode = str(plan.get('mode', '') or '')
        if mode != 'rename':
            if mode == 'target-exists' and target_dir is not None:
                actions.append(f'SKIP {source_dir} -> {target_dir} (target_exists)')
            else:
                actions.append(f'SKIP {source_dir} -> <YYYY-MM-DD-slug> (unresolved_name)')
            continue
        if not source_dir.is_dir():
            actions.append(f'SKIP {source_dir} -> {target_dir} (source_missing)')
            continue
        if target_dir is None:
            actions.append(f'SKIP {source_dir} -> <YYYY-MM-DD-slug> (unresolved_name)')
            continue
        if target_dir.exists():
            actions.append(f'SKIP {source_dir} -> {target_dir} (target_exists)')
            continue
        source_dir.replace(target_dir)
        _rewrite_archive_self_references(
            target_dir,
            old_name=source_dir.name,
            new_name=target_dir.name,
        )
        actions.append(f'RENAME {source_dir} -> {target_dir}')
    return actions


# ============================================================================
# Private Helpers
# ============================================================================


def _infer_canonical_archive_dir_name(snapshot: ArchiveSnapshot, folder: ArchiveChangeDir) -> str:
    """Return a canonical archive directory name when one can be inferred.

    Args:
        snapshot (ArchiveSnapshot): Preloaded archive inventory snapshot.
        folder (ArchiveChangeDir): Noncanonical archive directory entry.

    Returns:
        str: Canonical ``YYYY-MM-DD-slug`` name, or an empty string when unresolved.
    """
    name = folder.path.name
    if CANONICAL_ARCHIVE_DIR_RE.match(name):
        return name
    for pattern in (
        NONCANONICAL_TRAILING_COMPACT_DATE_RE,
        NONCANONICAL_LEADING_COMPACT_DATE_RE,
        NONCANONICAL_TRAILING_DASH_DATE_RE,
    ):
        match = pattern.match(name)
        if match is None:
            continue
        date_token = _normalize_archive_date_token(str(match.group('date')))
        slug = _build_archive_slug(
            str(match.groupdict().get('slug', '') or ''),
            str(match.groupdict().get('suffix', '') or ''),
        )
        if date_token and slug:
            return '{0}-{1}'.format(date_token, slug)
    date_token = _resolve_archive_folder_date(snapshot, folder)
    slug = _sanitize_archive_slug(name)
    if date_token and slug:
        return '{0}-{1}'.format(date_token, slug)
    return ''


def _resolve_archive_folder_date(snapshot: ArchiveSnapshot, folder: ArchiveChangeDir) -> str:
    """Return the best available archive date from proposal or metadata.

    Args:
        snapshot (ArchiveSnapshot): Preloaded archive inventory snapshot.
        folder (ArchiveChangeDir): Archive directory entry to inspect.

    Returns:
        str: ``YYYY-MM-DD`` date when available, otherwise an empty string.
    """
    proposal_path = folder.proposal_path
    if proposal_path.is_file():
        proposal_text = snapshot.text_for(proposal_path)
        proposal_date = _frontmatter_created_date(proposal_text)
        if proposal_date:
            return proposal_date
    metadata_path = folder.metadata_path
    if metadata_path.is_file():
        metadata_text = snapshot.text_for(metadata_path)
        for line in metadata_text.splitlines():
            match = METADATA_CREATED_RE.match(line.strip())
            if match is not None:
                return str(match.group('date'))
    return ''


def _normalize_archive_date_token(token: str) -> str:
    """Normalize compact or dashed date tokens to ``YYYY-MM-DD``.

    Args:
        token (str): Date token from a folder name.

    Returns:
        str: Normalized ISO date string, or an empty string when invalid.
    """
    raw = str(token or '').strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', raw):
        return raw
    if re.fullmatch(r'\d{8}', raw):
        return '{0}-{1}-{2}'.format(raw[:4], raw[4:6], raw[6:8])
    return ''


def _build_archive_slug(slug: str, suffix: str) -> str:
    """Return one normalized archive slug from slug and optional suffix parts.

    Args:
        slug (str): Primary slug text.
        suffix (str): Optional trailing suffix segment.

    Returns:
        str: Normalized slug text.
    """
    parts = [_sanitize_archive_slug(slug)]
    normalized_suffix = _sanitize_archive_slug(suffix)
    if normalized_suffix:
        parts.append(normalized_suffix)
    return '-'.join(part for part in parts if part)


def _sanitize_archive_slug(value: str) -> str:
    """Return a normalized archive slug fragment.

    Args:
        value (str): Raw slug fragment.

    Returns:
        str: Normalized fragment using ``[A-Za-z0-9._-]`` characters.
    """
    return re.sub(
        r'-{2,}',
        '-',
        re.sub(r'[^A-Za-z0-9._-]+', '-', str(value or '').strip()),
    ).strip('-')


def _rewrite_archive_self_references(folder: Path, *, old_name: str, new_name: str) -> None:
    """Rewrite archive-local self references after a directory rename.

    Args:
        folder (Path): Renamed archive directory.
        old_name (str): Previous directory name.
        new_name (str): New canonical directory name.
    """
    old_marker = 'openspec/changes/archive/{0}/'.format(old_name)
    new_marker = 'openspec/changes/archive/{0}/'.format(new_name)
    for path in sorted(folder.rglob('*.md')):
        if not path.is_file():
            continue
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        if old_marker not in text:
            continue
        write_text(
            path,
            text.replace(old_marker, new_marker),
            encoding='utf-8',
            newline='\n',
        )

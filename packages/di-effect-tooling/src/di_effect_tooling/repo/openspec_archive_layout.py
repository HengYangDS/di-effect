"""OpenSpec archive layout normalization helpers.

Responsibility: Normalize legacy OpenSpec archive notes into canonical archive directories.
Usage: Import from maintenance scripts that inspect or migrate legacy archive notes.
Boundary: Filesystem-only helpers; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LEGACY_ARCHIVE_CONTROL_NAMES',
    'OPENSPEC_ARCHIVE_ROOT',
    'apply_archive_cleanup',
    'apply_legacy_archive_normalization',
    'collect_archive_bucket_dirs',
    'collect_canonical_archive_dirs',
    'collect_legacy_flat_archive_files',
    'collect_legacy_archive_redirect_files',
    'plan_legacy_archive_tasks_sync',
    'plan_legacy_archive_normalization',
    'render_legacy_archive_tasks',
    'render_legacy_archive_redirect',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_ARCHIVE_ROOT = 'openspec/changes/archive'
LEGACY_ARCHIVE_CONTROL_NAMES = {'README.md'}
PROPOSAL_NAME = 'proposal.md'
METADATA_NAME = '.openspec.yaml'
TASKS_NAME = 'tasks.md'
LEGACY_BUCKET_DEPTH = 2
REDIRECT_TITLE = '# Legacy Archive Redirect'

FILENAME_DATE_RE = re.compile(r'^(?P<date>\d{4}-\d{2}-\d{2})(?:-|$)')
FRONTMATTER_DATE_RE = re.compile(r'^date:\s*(?P<date>\d{4}-\d{2}-\d{2})\s*$')
ARCHIVE_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')
CANONICAL_ARCHIVE_DIR_RE = re.compile(r'^\d{4}-\d{2}-\d{2}-.+')
TITLE_RE = re.compile(r'^#\s+(?P<title>.+?)\s*$', flags=re.MULTILINE)

# ============================================================================
# Public API
# ============================================================================


def collect_legacy_flat_archive_files(archive_root: Path) -> List[Path]:
    """Return legacy flat archive markdown files.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Markdown files stored directly under legacy monthly buckets.
    """
    if not archive_root.is_dir():
        return []
    files: List[Path] = []
    for path in sorted(archive_root.rglob('*.md')):
        if not path.is_file():
            continue
        if path.name in LEGACY_ARCHIVE_CONTROL_NAMES:
            continue
        rel = path.relative_to(archive_root)
        if len(rel.parts) != LEGACY_BUCKET_DEPTH:
            continue
        if not ARCHIVE_BUCKET_RE.match(rel.parts[0]):
            continue
        files.append(path)
    return files


def collect_legacy_archive_redirect_files(archive_root: Path) -> List[Path]:
    """Return legacy redirect files still living under monthly buckets.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Redirect markdown files created during prior normalization runs.
    """
    redirects: List[Path] = []
    for path in collect_legacy_flat_archive_files(archive_root):
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        if _is_legacy_archive_redirect(text):
            redirects.append(path)
    return redirects


def collect_archive_bucket_dirs(archive_root: Path) -> List[Path]:
    """Return legacy monthly archive bucket directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Legacy bucket directories named like ``YYYY-MM``.
    """
    if not archive_root.is_dir():
        return []
    buckets: List[Path] = []
    for child in sorted(archive_root.iterdir()):
        if child.is_dir() and ARCHIVE_BUCKET_RE.match(child.name):
            buckets.append(child)
    return buckets


def collect_canonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return canonical archive directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Canonical archive directories named like ``YYYY-MM-DD-slug``.
    """
    if not archive_root.is_dir():
        return []
    folders: List[Path] = []
    for child in sorted(archive_root.iterdir()):
        if child.is_dir() and CANONICAL_ARCHIVE_DIR_RE.match(child.name):
            folders.append(child)
    return folders


def plan_legacy_archive_normalization(archive_root: Path) -> Tuple[List[Dict[str, str]], List[str]]:
    """Build normalization plans for legacy flat archive notes.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        Tuple[List[Dict[str, str]], List[str]]: Planned migrations and skipped-action notes.
    """
    plans: List[Dict[str, str]] = []
    skipped: List[str] = []
    for source in collect_legacy_flat_archive_files(archive_root):
        target_dir = archive_root / source.stem
        proposal_path = target_dir / PROPOSAL_NAME
        metadata_path = target_dir / METADATA_NAME
        text = read_text(source, encoding='utf-8-sig', errors='replace')
        if target_dir.exists():
            if _is_legacy_archive_redirect(text):
                continue
            skipped.append(f'SKIP {source} -> {target_dir} (target_exists)')
            continue
        plans.append(
            {
                'source': source.as_posix(),
                'target_dir': target_dir.as_posix(),
                'proposal_path': proposal_path.as_posix(),
                'metadata_path': metadata_path.as_posix(),
                'created': _resolve_created_date(source, text),
            }
        )
    return plans, skipped


def apply_legacy_archive_normalization(plans: List[Dict[str, str]]) -> List[str]:
    """Apply folder-based normalization plans for legacy flat archive notes.

    Args:
        plans (List[Dict[str, str]]): Planned archive migrations to execute.

    Returns:
        List[str]: Action log entries describing work performed or skipped.
    """
    actions: List[str] = []
    for plan in plans:
        source = Path(plan['source'])
        target_dir = Path(plan['target_dir'])
        proposal_path = Path(plan['proposal_path'])
        metadata_path = Path(plan['metadata_path'])
        if not source.is_file():
            actions.append(f'SKIP {source} -> {target_dir} (source_missing)')
            continue
        if target_dir.exists():
            actions.append(f'SKIP {source} -> {target_dir} (target_exists)')
            continue
        target_dir.mkdir(parents=True, exist_ok=True)
        source.replace(proposal_path)
        write_text(
            metadata_path,
            _render_metadata(str(plan['created'])),
            encoding='utf-8',
            newline='\n',
        )
        write_text(
            source,
            render_legacy_archive_redirect(
                source_name=source.name,
                target_dir=target_dir,
                proposal_path=proposal_path,
            ),
            encoding='utf-8',
            newline='\n',
        )
        actions.append(f'MIGRATE {source} -> {proposal_path}')
    return actions


def plan_legacy_archive_tasks_sync(archive_root: Path) -> List[Dict[str, str]]:
    """Return plans for canonical archive folders that still need tasks artifacts.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Dict[str, str]]: Planned task artifact materializations.
    """
    plans: List[Dict[str, str]] = []
    for folder in collect_canonical_archive_dirs(archive_root):
        tasks_path = folder / TASKS_NAME
        proposal_path = folder / PROPOSAL_NAME
        if tasks_path.exists() or not proposal_path.is_file():
            continue
        proposal_text = read_text(proposal_path, encoding='utf-8-sig', errors='replace')
        plans.append(
            {
                'folder': folder.as_posix(),
                'tasks_path': tasks_path.as_posix(),
                'title': _resolve_archive_title(proposal_text, folder.name),
            }
        )
    return plans


def apply_archive_cleanup(archive_root: Path) -> List[str]:
    """Materialize archive tasks and remove legacy bucket residue.

    Args:
        archive_root (Path): Archive root directory to clean.

    Returns:
        List[str]: Action log entries for materialized tasks and removed residue.
    """
    actions: List[str] = []
    for plan in plan_legacy_archive_tasks_sync(archive_root):
        tasks_path = Path(plan['tasks_path'])
        write_text(
            tasks_path,
            render_legacy_archive_tasks(title=str(plan['title'])),
            encoding='utf-8',
            newline='\n',
        )
        actions.append(f'MATERIALIZE {tasks_path}')
    for redirect_path in collect_legacy_archive_redirect_files(archive_root):
        if redirect_path.is_file():
            redirect_path.unlink()
            actions.append(f'REMOVE {redirect_path}')
    for bucket in collect_archive_bucket_dirs(archive_root):
        try:
            next(bucket.iterdir())
        except StopIteration:
            bucket.rmdir()
            actions.append(f'RMDIR {bucket}')
    return actions


def render_legacy_archive_redirect(
    *,
    source_name: str,
    target_dir: Path,
    proposal_path: Path,
) -> str:
    """Render a stable-path redirect note for a normalized legacy archive file.

    Args:
        source_name (str): Original flat archive markdown filename.
        target_dir (Path): Canonical archive directory for the change.
        proposal_path (Path): Canonical proposal artifact path.

    Returns:
        str: Redirect note content.
    """
    canonical_dir = _display_archive_path(target_dir) + '/'
    canonical_proposal = _display_archive_path(proposal_path)
    return '\n'.join(
        [
            REDIRECT_TITLE,
            '',
            'This archived change was normalized into the canonical folder-based archive layout.',
            '',
            '- Original flat archive note: `{0}`'.format(source_name),
            '- Canonical archive folder: `{0}`'.format(canonical_dir),
            '- Canonical proposal artifact: `{0}`'.format(canonical_proposal),
            '',
            'Use the folder-based archive as the source of truth. This file remains as a',
            'stable-path compatibility pointer for older links and references.',
        ]
    )


def render_legacy_archive_tasks(*, title: str) -> str:
    """Render a reconstructed archive tasks artifact for a migrated archive.

    Args:
        title (str): Best-effort archive title to include in the task heading.

    Returns:
        str: Canonical archive ``tasks.md`` content.
    """
    normalized_title = _normalize_archive_title(title)
    return (
        '\n'.join(
            [
                '# Tasks: {0}'.format(normalized_title),
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 6/6 completed',
                '- Last Updated: {0}'.format(_today_utc()),
                '- Historical Note: This archive entry was normalized from a legacy flat proposal note; original task and design artifacts were not preserved in the source layout.',
                '',
                '## 1. Historical Record Preservation',
                '',
                '- [x] 1.1 Preserve the archived proposal artifact as the primary historical record.',
                '- [x] 1.2 Retain canonical archive metadata in `.openspec.yaml`.',
                '',
                '## 2. Archive Normalization',
                '',
                '- [x] 2.1 Normalize the change into `openspec/changes/archive/<date-slug>/`.',
                '- [x] 2.2 Remove legacy monthly bucket indirection from the archive layout.',
                '',
                '## 3. Traceability',
                '',
                '- [x] 3.1 Keep the canonical archive folder as the only active source of truth for this archived change.',
                '- [x] 3.2 Record that missing historical design or delta artifacts were unavailable in the legacy source material.',
            ]
        )
        + '\n'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_created_date(source: Path, text: str) -> str:
    """Resolve a best-effort created date for migrated archive metadata.

    Args:
        source (Path): Legacy proposal path being normalized.
        text (str): Proposal text used for frontmatter inspection.

    Returns:
        str: Created date in ``YYYY-MM-DD`` format.
    """
    frontmatter_date = _frontmatter_created_date(text)
    if frontmatter_date:
        return frontmatter_date
    filename_match = FILENAME_DATE_RE.match(source.stem)
    if filename_match:
        return str(filename_match.group('date'))
    try:
        stat = source.stat()
    except OSError:
        return '1970-01-01'
    return datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).strftime('%Y-%m-%d')


def _frontmatter_created_date(text: str) -> str:
    """Return a created date token from YAML frontmatter when present.

    Args:
        text (str): Proposal text to inspect.

    Returns:
        str: Created date from frontmatter, or an empty string when unavailable.
    """
    lines = str(text or '').splitlines()
    if not lines or lines[0].strip() != '---':
        return ''
    for line in lines[1:40]:
        stripped = line.strip()
        if stripped == '---':
            break
        match = FRONTMATTER_DATE_RE.match(stripped)
        if match:
            return str(match.group('date'))
    return ''


def _render_metadata(created: str) -> str:
    """Render canonical OpenSpec metadata for a migrated archive folder.

    Args:
        created (str): Created date to persist in metadata.

    Returns:
        str: Serialized ``.openspec.yaml`` content.
    """
    return (
        '\n'.join(
            [
                'schema: spec-driven',
                'created: {0}'.format(created),
            ]
        )
        + '\n'
    )


def _is_legacy_archive_redirect(text: str) -> bool:
    """Return whether text is a compatibility redirect left after normalization.

    Args:
        text (str): Markdown text to inspect.

    Returns:
        bool: ``True`` when the text starts with the redirect heading.
    """
    return str(text or '').lstrip().startswith(REDIRECT_TITLE)


def _display_archive_path(path: Path) -> str:
    """Render a repo-relative archive path when the path lives under archive root.

    Args:
        path (Path): Path to render.

    Returns:
        str: Repo-relative archive path when possible, otherwise the original POSIX path.
    """
    parts = path.as_posix().split('/')
    marker = OPENSPEC_ARCHIVE_ROOT.split('/')
    limit = len(parts) - len(marker) + 1
    for index in range(max(limit, 0)):
        if parts[index : index + len(marker)] == marker:
            return '/'.join(parts[index:])
    return path.as_posix()


def _resolve_archive_title(text: str, fallback_slug: str) -> str:
    """Return the best-effort archive title from proposal text or slug.

    Args:
        text (str): Proposal text to inspect for a heading.
        fallback_slug (str): Fallback slug used when the proposal lacks a title.

    Returns:
        str: Normalized archive title.
    """
    match = TITLE_RE.search(str(text or ''))
    if match:
        return _normalize_archive_title(str(match.group('title')))
    return _normalize_archive_title(fallback_slug)


def _normalize_archive_title(title: str) -> str:
    """Normalize an archive title for generated task headings.

    Args:
        title (str): Raw archive title.

    Returns:
        str: Normalized title text.
    """
    normalized = str(title or '').strip()
    if normalized.lower().startswith('proposal:'):
        normalized = normalized.split(':', 1)[1].strip()
    if normalized:
        return normalized
    return 'Archived Change'


def _today_utc() -> str:
    """Return today's UTC date in ``YYYY-MM-DD`` format.

    Returns:
        str: Current UTC date.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%d')

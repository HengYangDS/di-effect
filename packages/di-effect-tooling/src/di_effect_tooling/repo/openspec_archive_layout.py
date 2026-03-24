"""Helpers for normalizing legacy OpenSpec archive layout.

Responsibility: Plan and apply canonical OpenSpec archive directory normalization.
Usage: Import from maintenance scripts that need to inspect or migrate legacy archive notes.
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
    'apply_legacy_archive_normalization',
    'collect_legacy_flat_archive_files',
    'plan_legacy_archive_normalization',
    'render_legacy_archive_redirect',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_ARCHIVE_ROOT = 'openspec/changes/archive'
LEGACY_ARCHIVE_CONTROL_NAMES = {'README.md'}
PROPOSAL_NAME = 'proposal.md'
METADATA_NAME = '.openspec.yaml'
LEGACY_BUCKET_DEPTH = 2

FILENAME_DATE_RE = re.compile(r'^(?P<date>\d{4}-\d{2}-\d{2})(?:-|$)')
FRONTMATTER_DATE_RE = re.compile(r'^date:\s*(?P<date>\d{4}-\d{2}-\d{2})\s*$')
ARCHIVE_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')

# ============================================================================
# Public API
# ============================================================================


def collect_legacy_flat_archive_files(archive_root: Path) -> List[Path]:
    """Return legacy flat archive markdown files grouped directly under archive buckets."""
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


def plan_legacy_archive_normalization(archive_root: Path) -> Tuple[List[Dict[str, str]], List[str]]:
    """Build normalization plans for legacy flat archive markdown files."""
    plans: List[Dict[str, str]] = []
    skipped: List[str] = []
    for source in collect_legacy_flat_archive_files(archive_root):
        target_dir = archive_root / source.stem
        proposal_path = target_dir / PROPOSAL_NAME
        metadata_path = target_dir / METADATA_NAME
        if target_dir.exists():
            skipped.append(f'SKIP {source} -> {target_dir} (target_exists)')
            continue
        text = read_text(source, encoding='utf-8-sig', errors='replace')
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
    """Apply folder-based normalization plans for legacy flat archive markdown files."""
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


def render_legacy_archive_redirect(
    *,
    source_name: str,
    target_dir: Path,
    proposal_path: Path,
) -> str:
    """Render one stable-path redirect note for a normalized legacy archive file."""
    canonical_dir = _display_archive_path(target_dir) + '/'
    canonical_proposal = _display_archive_path(proposal_path)
    return '\n'.join(
        [
            '# Legacy Archive Redirect',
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


# ============================================================================
# Helpers
# ============================================================================


def _resolve_created_date(source: Path, text: str) -> str:
    """Resolve one best-effort created date for migrated archive metadata."""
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
    """Return one date token from YAML frontmatter when present."""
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
    """Render canonical OpenSpec metadata for one migrated archive folder."""
    return '\n'.join(
        [
            'schema: spec-driven',
            'created: {0}'.format(created),
        ]
    ) + '\n'


def _display_archive_path(path: Path) -> str:
    """Render one repo-relative archive path when the path lives under archive root."""
    parts = path.as_posix().split('/')
    marker = OPENSPEC_ARCHIVE_ROOT.split('/')
    limit = len(parts) - len(marker) + 1
    for index in range(max(limit, 0)):
        if parts[index : index + len(marker)] == marker:
            return '/'.join(parts[index:])
    return path.as_posix()

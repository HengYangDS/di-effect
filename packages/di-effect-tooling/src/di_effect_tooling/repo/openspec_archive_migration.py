"""Migration helpers for legacy flat OpenSpec archive notes.

Responsibility: plan and apply folder-based normalization for legacy archive proposals.
Usage: imported by archive maintenance entrypoints and archive cleanup tests.
Boundary: mutates archive files/directories only; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo._openspec_archive_common import FILENAME_DATE_RE
from di_effect_tooling.repo._openspec_archive_common import METADATA_NAME
from di_effect_tooling.repo._openspec_archive_common import PROPOSAL_NAME
from di_effect_tooling.repo._openspec_archive_common import REDIRECT_TITLE
from di_effect_tooling.repo._openspec_archive_common import _display_archive_path
from di_effect_tooling.repo._openspec_archive_common import _frontmatter_created_date
from di_effect_tooling.repo._openspec_archive_common import _is_legacy_archive_redirect
from di_effect_tooling.repo._openspec_archive_common import _render_metadata
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_flat_archive_files

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_legacy_archive_normalization',
    'plan_legacy_archive_normalization',
    'render_legacy_archive_redirect',
]

# ============================================================================
# Public API
# ============================================================================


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

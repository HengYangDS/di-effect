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
    'apply_noncanonical_archive_renames',
    'collect_archive_change_dirs',
    'collect_archive_bucket_dirs',
    'collect_canonical_archive_dirs',
    'collect_legacy_flat_archive_files',
    'collect_legacy_archive_redirect_files',
    'collect_noncanonical_archive_dirs',
    'plan_noncanonical_archive_renames',
    'plan_archive_reference_sync',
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
METADATA_CREATED_RE = re.compile(r'^created:\s*(?P<date>\d{4}-\d{2}-\d{2})\s*$')
ARCHIVE_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')
CANONICAL_ARCHIVE_DIR_RE = re.compile(r'^\d{4}-\d{2}-\d{2}-.+')
TITLE_RE = re.compile(r'^#\s+(?P<title>.+?)\s*$', flags=re.MULTILINE)
CHECKBOX_DONE_RE = re.compile(r'(?m)^- \[x\] ')
CHECKBOX_OPEN_RE = re.compile(r'(?m)^- \[ \] ')
CHECKBOX_TOTAL_RE = re.compile(r'(?m)^- \[[ x]\] ')
PROGRESS_RE = re.compile(r'(?m)^- Progress: (?P<done>\d+)/(?P<total>\d+) completed\s*$')
STATE_RE = re.compile(r'(?m)^- State: (?P<state>[^\r\n]+)\s*$')
LAST_UPDATED_RE = re.compile(r'(?m)^- Last Updated: \d{4}-\d{2}-\d{2}\s*$')
HISTORICAL_NOTE_RE = re.compile(r'(?m)^- Historical Note: .*$')
NONCANONICAL_TRAILING_COMPACT_DATE_RE = re.compile(
    r'^(?P<slug>.+)-(?P<date>\d{8})(?:-(?P<suffix>[A-Za-z0-9._-]+))?$'
)
NONCANONICAL_LEADING_COMPACT_DATE_RE = re.compile(r'^(?P<date>\d{8})-(?P<slug>.+)$')
NONCANONICAL_TRAILING_DASH_DATE_RE = re.compile(
    r'^(?P<slug>.+)-(?P<date>\d{4}-\d{2}-\d{2})(?:-(?P<suffix>[A-Za-z0-9._-]+))?$'
)
SPEC_DELTA_DIRECT_RE = re.compile(r'^- `(?P<path>[^`]+)`\s*$')
SPEC_DELTA_SUPERSEDES_RE = re.compile(r'^- Supersedes `(?P<path>[^`]+)`\s*$')
LEGACY_ACTIVE_CHANGE_RE = re.compile(
    r'openspec/changes/active/(?P<slug>[A-Za-z0-9][A-Za-z0-9._-]*)\.md'
)
LEGACY_ACTIVE_CHANGE_ROOT_RE = re.compile(r'openspec/changes/active(?=[`\s),.;:!?]|$)')

LEGACY_TEXT_REPLACEMENTS: Tuple[Tuple[str, str], ...] = (
    ('openspec/changes/active/*.md', 'openspec/changes/<slug>/'),
    ('openspec/specs/active/0001-open-spec-process.md', 'openspec/specs/governance/spec.md'),
    (
        'openspec/specs/active/0002-architecture-tooling-structurizr.md',
        'openspec/specs/architecture/spec.md',
    ),
    (
        'openspec/specs/active/0003-architecture-tooling-likec4.md',
        'openspec/specs/architecture/spec.md',
    ),
    (
        'openspec/specs/active/0004-architecture-checks-python.md',
        'openspec/specs/architecture/spec.md',
    ),
    (
        'openspec/specs/active/0005-quality-tooling-baseline.md',
        'openspec/specs/quality/spec.md',
    ),
    (
        'openspec/specs/active/0006-enterprise-agentic-control-plane.md',
        'openspec/specs/agentic/spec.md',
    ),
    (
        'openspec/specs/active/0006-global-refactor-reuse-decoupling.md',
        'openspec/specs/architecture/spec.md',
    ),
    (
        'openspec/specs/active/0007-enterprise-agentic-collaboration-platform.md',
        'openspec/specs/agentic/spec.md',
    ),
    (
        'openspec/specs/active/0008-provider-boundary-and-control-plane-lock.md',
        'openspec/specs/agentic/spec.md',
    ),
    (
        'openspec/decisions/active/0001-open-spec-governance.md',
        'docs/dec/current/dec-001-open-spec-governance.md',
    ),
    (
        'openspec/decisions/active/0002-architecture-tooling-structurizr.md',
        'docs/dec/current/dec-002-architecture-tooling-structurizr.md',
    ),
    (
        'openspec/decisions/active/0003-architecture-tooling-likec4.md',
        'docs/dec/current/dec-003-architecture-tooling-likec4.md',
    ),
    (
        'openspec/decisions/active/0004-architecture-checks-python.md',
        'docs/dec/current/dec-004-architecture-checks-python.md',
    ),
    (
        'openspec/decisions/active/0006-enterprise-agentic-control-plane.md',
        'docs/dec/current/dec-006-enterprise-agentic-control-plane.md',
    ),
    (
        'openspec/decisions/active/0007-provider-boundary-and-single-master-enforcement.md',
        'docs/dec/current/dec-007-provider-boundary-and-single-master-enforcement.md',
    ),
    (
        'openspec/decisions/archive/0005-superseded-sdd-tooling-selection.md',
        'docs/dec/archives/dec-005-superseded-sdd-tooling-selection.md',
    ),
    ('openspec/decisions/README.md', 'docs/dec/README.md'),
)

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


def collect_archive_change_dirs(archive_root: Path) -> List[Path]:
    """Return archive change directories stored directly under archive root.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Root-level archive directories excluding legacy monthly buckets.
    """
    if not archive_root.is_dir():
        return []
    folders: List[Path] = []
    for child in sorted(archive_root.iterdir()):
        if not child.is_dir():
            continue
        if ARCHIVE_BUCKET_RE.match(child.name):
            continue
        folders.append(child)
    return folders


def collect_canonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return canonical archive directories.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Canonical archive directories named like ``YYYY-MM-DD-slug``.
    """
    return [
        folder
        for folder in collect_archive_change_dirs(archive_root)
        if CANONICAL_ARCHIVE_DIR_RE.match(folder.name)
    ]


def collect_noncanonical_archive_dirs(archive_root: Path) -> List[Path]:
    """Return root-level archive directories whose names are not canonical.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Path]: Root-level archive directories that do not match ``YYYY-MM-DD-slug``.
    """
    return [
        folder
        for folder in collect_archive_change_dirs(archive_root)
        if not CANONICAL_ARCHIVE_DIR_RE.match(folder.name)
    ]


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
    """Return plans for archive folders that need task artifact materialization or sync.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Dict[str, str]]: Planned task artifact materializations or status syncs.
    """
    plans: List[Dict[str, str]] = []
    for folder in collect_archive_change_dirs(archive_root):
        tasks_path = folder / TASKS_NAME
        proposal_path = folder / PROPOSAL_NAME
        if not proposal_path.is_file():
            continue
        proposal_text = read_text(proposal_path, encoding='utf-8-sig', errors='replace')
        title = _resolve_archive_title(proposal_text, folder.name)
        if not tasks_path.exists():
            plans.append(
                {
                    'mode': 'materialize',
                    'folder': folder.as_posix(),
                    'tasks_path': tasks_path.as_posix(),
                    'title': title,
                }
            )
            continue
        tasks_text = read_text(tasks_path, encoding='utf-8-sig', errors='replace')
        if not _archive_tasks_need_sync(tasks_text):
            continue
        plans.append(
            {
                'mode': 'sync-status',
                'folder': folder.as_posix(),
                'tasks_path': tasks_path.as_posix(),
                'title': title,
            }
        )
    return plans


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
            plans.append(
                {
                    'path': path.as_posix(),
                    'content': normalized,
                }
            )
    return plans


def plan_noncanonical_archive_renames(archive_root: Path) -> List[Dict[str, str]]:
    """Return rename plans for archive directories that do not use canonical names.

    Args:
        archive_root (Path): Archive root directory to inspect.

    Returns:
        List[Dict[str, str]]: Planned archive directory renames or unresolved notes.
    """
    plans: List[Dict[str, str]] = []
    for folder in collect_noncanonical_archive_dirs(archive_root):
        target_name = _infer_canonical_archive_dir_name(folder)
        if not target_name:
            plans.append(
                {
                    'mode': 'unresolved',
                    'source_dir': folder.as_posix(),
                    'target_dir': '',
                }
            )
            continue
        target_dir = folder.parent / target_name
        if target_dir.exists():
            plans.append(
                {
                    'mode': 'target-exists',
                    'source_dir': folder.as_posix(),
                    'target_dir': target_dir.as_posix(),
                }
            )
            continue
        plans.append(
            {
                'mode': 'rename',
                'source_dir': folder.as_posix(),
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
            target_dir, old_name=source_dir.name, new_name=target_dir.name
        )
        actions.append(f'RENAME {source_dir} -> {target_dir}')
    return actions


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
        if plan.get('mode') == 'sync-status' and tasks_path.is_file():
            tasks_text = read_text(tasks_path, encoding='utf-8-sig', errors='replace')
            write_text(
                tasks_path,
                _sync_archive_tasks_status(tasks_text),
                encoding='utf-8',
                newline='\n',
            )
            actions.append(f'SYNC_STATUS {tasks_path}')
        else:
            write_text(
                tasks_path,
                render_legacy_archive_tasks(title=str(plan['title'])),
                encoding='utf-8',
                newline='\n',
            )
            actions.append(f'MATERIALIZE {tasks_path}')
    actions.extend(
        apply_noncanonical_archive_renames(plan_noncanonical_archive_renames(archive_root))
    )
    for plan in plan_archive_reference_sync(archive_root):
        path = Path(plan['path'])
        write_text(
            path,
            str(plan['content']),
            encoding='utf-8',
            newline='\n',
        )
        actions.append(f'REWRITE {path}')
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
                '---',
                '',
                '## Completed Work',
                '',
                '---',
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


def _repo_root_from_archive_root(archive_root: Path) -> Path:
    """Return the repository root inferred from ``openspec/changes/archive``.

    Args:
        archive_root (Path): Archive root path under the repository.

    Returns:
        Path: Repository root path.
    """
    return archive_root.parent.parent.parent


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


def _archive_tasks_need_sync(text: str) -> bool:
    """Return whether an archive task file needs its status block synchronized.

    Args:
        text (str): Existing archive task markdown.

    Returns:
        bool: ``True`` when archive status metadata is missing or inconsistent.
    """
    checked = len(CHECKBOX_DONE_RE.findall(text))
    total = len(CHECKBOX_TOTAL_RE.findall(text))
    if '## Status' not in str(text or ''):
        return True
    state_match = STATE_RE.search(text)
    if state_match is None or state_match.group('state').strip().lower() != 'archived':
        return True
    progress_match = PROGRESS_RE.search(text)
    if progress_match is None:
        return True
    if checked != total:
        return True
    if int(progress_match.group('done')) != total or int(progress_match.group('total')) != total:
        return True
    if LAST_UPDATED_RE.search(text) is None:
        return True
    lines = str(text or '').splitlines()
    status_index = next(
        (index for index, line in enumerate(lines) if line.strip() == '## Status'), -1
    )
    if status_index < 0:
        return True
    body_lines = list(lines[_status_block_end_index(lines, status_index) :])
    return _trim_trailing_blank_lines(body_lines) != _trim_trailing_blank_lines(
        _canonical_archive_task_body(body_lines)
    )


def _sync_archive_tasks_status(text: str) -> str:
    """Return archive tasks markdown with a canonical synchronized status block.

    Args:
        text (str): Existing archive task markdown.

    Returns:
        str: Archive task markdown with synchronized archive status lines.
    """
    normalized_text = _mark_archive_tasks_complete(text)
    lines = normalized_text.splitlines()
    note_match = HISTORICAL_NOTE_RE.search(normalized_text)
    checked = len(CHECKBOX_DONE_RE.findall(normalized_text))
    total = len(CHECKBOX_TOTAL_RE.findall(normalized_text))
    status_lines = [
        '## Status',
        '',
        '- State: archived',
        '- Progress: {0}/{1} completed'.format(checked, total),
        '- Last Updated: {0}'.format(_today_utc()),
    ]
    if note_match is not None:
        status_lines.append(str(note_match.group(0)))
    status_lines.append('')

    status_index = next(
        (index for index, line in enumerate(lines) if line.strip() == '## Status'), -1
    )
    if status_index >= 0:
        body_lines = _canonical_archive_task_body(
            lines[_status_block_end_index(lines, status_index) :]
        )
        new_lines = lines[:status_index] + status_lines + body_lines
        return '\n'.join(new_lines).rstrip() + '\n'

    if lines and lines[0].startswith('# '):
        body_index = 1
        while body_index < len(lines) and not lines[body_index].strip():
            body_index += 1
        body_lines = _canonical_archive_task_body(lines[body_index:])
        new_lines = [lines[0], '', *status_lines, *body_lines]
        return '\n'.join(new_lines).rstrip() + '\n'

    return '\n'.join(status_lines + _canonical_archive_task_body(lines)).rstrip() + '\n'


def _canonical_archive_task_body(lines: List[str]) -> List[str]:
    """Return canonical archive task body lines after the status block.

    Args:
        lines (List[str]): Existing archive task body lines.

    Returns:
        List[str]: Canonical body lines with stable thematic breaks and headings.
    """
    normalized_body = _normalize_archive_task_body(lines)
    if not normalized_body:
        return []
    return ['---', '', *normalized_body]


def _normalize_archive_task_body(lines: List[str]) -> List[str]:
    """Return archive task body lines with a section heading when needed.

    Args:
        lines (List[str]): Existing archive task body lines.

    Returns:
        List[str]: Archive task body lines with a normalized section heading.
    """
    body = list(lines)
    while body and not body[0].strip():
        body = body[1:]
    while body and body[0].strip() == '---':
        body = body[1:]
        while body and not body[0].strip():
            body = body[1:]
    if not body:
        return []
    if body[0].strip() == '## Completed Work':
        return ['## Completed Work', '', *_normalize_archive_completed_work_tail(body[1:])]
    if body[0].startswith('## '):
        return ['## Completed Work', '', '---', '', *body]
    return ['## Completed Work', '', *body]


def _normalize_archive_completed_work_tail(lines: List[str]) -> List[str]:
    """Return canonical tail lines that follow ``## Completed Work``.

    Args:
        lines (List[str]): Existing lines after the completed-work heading.

    Returns:
        List[str]: Canonical completed-work tail lines.
    """
    tail = list(lines)
    while True:
        changed = False
        while tail and not tail[0].strip():
            tail = tail[1:]
            changed = True
        if tail and tail[0].strip() == '## Completed Work':
            tail = tail[1:]
            changed = True
            continue
        if tail and tail[0].strip() == '---':
            tail = tail[1:]
            changed = True
            continue
        if not changed:
            break
    if not tail:
        return []
    if tail[0].startswith('## '):
        return ['---', '', *tail]
    return tail


def _mark_archive_tasks_complete(text: str) -> str:
    """Return archive tasks text with all task checkboxes marked complete.

    Args:
        text (str): Existing archive task markdown.

    Returns:
        str: Archive task markdown with unchecked tasks closed.
    """
    return CHECKBOX_OPEN_RE.sub('- [x] ', str(text or ''))


def _status_block_end_index(lines: List[str], status_index: int) -> int:
    """Return the first body-line index after an archive status block.

    Args:
        lines (List[str]): Full task file lines.
        status_index (int): Index of the ``## Status`` heading.

    Returns:
        int: Line index where the task body begins.
    """
    index = status_index + 1
    while index < len(lines):
        stripped = lines[index].strip()
        if not stripped:
            index += 1
            continue
        if lines[index].startswith('## ') and index > status_index + 1:
            return index
        if stripped.startswith('- State:'):
            index += 1
            continue
        if stripped.startswith('- Progress:'):
            index += 1
            continue
        if stripped.startswith('- Last Updated:'):
            index += 1
            continue
        if stripped.startswith('- Historical Note:'):
            index += 1
            continue
        return index
    return index


def _trim_trailing_blank_lines(lines: List[str]) -> List[str]:
    """Return lines without trailing blank rows.

    Args:
        lines (List[str]): Lines to normalize.

    Returns:
        List[str]: Lines without trailing blank rows.
    """
    trimmed = list(lines)
    while trimmed and not trimmed[-1].strip():
        trimmed.pop()
    return trimmed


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


def _infer_canonical_archive_dir_name(folder: Path) -> str:
    """Return a canonical archive directory name when one can be inferred.

    Args:
        folder (Path): Noncanonical archive directory.

    Returns:
        str: Canonical ``YYYY-MM-DD-slug`` name, or an empty string when unresolved.
    """
    name = folder.name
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
    date_token = _resolve_archive_folder_date(folder)
    slug = _sanitize_archive_slug(name)
    if date_token and slug:
        return '{0}-{1}'.format(date_token, slug)
    return ''


def _resolve_archive_folder_date(folder: Path) -> str:
    """Return the best available archive date from proposal or metadata.

    Args:
        folder (Path): Archive directory to inspect.

    Returns:
        str: ``YYYY-MM-DD`` date when available, otherwise an empty string.
    """
    proposal_path = folder / PROPOSAL_NAME
    if proposal_path.is_file():
        proposal_text = read_text(proposal_path, encoding='utf-8-sig', errors='replace')
        proposal_date = _frontmatter_created_date(proposal_text)
        if proposal_date:
            return proposal_date
    metadata_path = folder / METADATA_NAME
    if metadata_path.is_file():
        metadata_text = read_text(metadata_path, encoding='utf-8-sig', errors='replace')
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


def _resolve_change_reference(root: Path, slug: str) -> str:
    """Resolve a legacy flat active change path to the current canonical folder path.

    Args:
        root (Path): Repository root used to inspect current change directories.
        slug (str): Change slug from a legacy flat markdown path.

    Returns:
        str: Canonical change folder path.
    """
    archive_dir = root / OPENSPEC_ARCHIVE_ROOT / slug
    if archive_dir.is_dir():
        return 'openspec/changes/archive/{0}/'.format(slug)
    active_dir = root / 'openspec' / 'changes' / slug
    if active_dir.is_dir():
        return 'openspec/changes/{0}/'.format(slug)
    return 'openspec/changes/{0}/'.format(slug)


def _today_utc() -> str:
    """Return today's UTC date in ``YYYY-MM-DD`` format.

    Returns:
        str: Current UTC date.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%d')

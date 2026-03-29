"""Shared constants and pure helpers for OpenSpec archive modules.

Responsibility: centralize archive-layout constants and reusable text/path helpers.
Usage: imported by focused archive modules that plan or apply normalization work.
Boundary: pure normalization helpers only; no filesystem tree scans or process access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = ['LEGACY_ARCHIVE_CONTROL_NAMES', 'OPENSPEC_ARCHIVE_ROOT']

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
CHECKBOX_OPEN_RE = re.compile(r'(?m)^- \[ \] ')
HISTORICAL_NOTE_RE = re.compile(r'(?m)^- Historical Note: .*$')
THEMATIC_BREAK_RE = re.compile(r'^[ \t]*(?:-{3,}|_{3,})[ \t]*$')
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
    (
        'openspec/specs/active/0001-open-spec-process.md',
        'openspec/specs/README.md#governance-oriented',
    ),
    (
        'openspec/specs/active/0002-architecture-tooling-structurizr.md',
        'openspec/specs/README.md#architecture-oriented',
    ),
    (
        'openspec/specs/active/0003-architecture-tooling-likec4.md',
        'openspec/specs/README.md#architecture-oriented',
    ),
    (
        'openspec/specs/active/0004-architecture-checks-python.md',
        'openspec/specs/README.md#architecture-oriented',
    ),
    (
        'openspec/specs/active/0005-quality-tooling-baseline.md',
        'openspec/specs/README.md#quality-oriented',
    ),
    (
        'openspec/specs/active/0006-enterprise-agentic-control-plane.md',
        'openspec/specs/README.md#agentic-oriented',
    ),
    (
        'openspec/specs/active/0006-global-refactor-reuse-decoupling.md',
        'openspec/specs/README.md#architecture-oriented',
    ),
    (
        'openspec/specs/active/0007-enterprise-agentic-collaboration-platform.md',
        'openspec/specs/README.md#agentic-oriented',
    ),
    (
        'openspec/specs/active/0008-provider-boundary-and-control-plane-lock.md',
        'openspec/specs/README.md#agentic-oriented',
    ),
    (
        'openspec/specs/governance/spec.md',
        'openspec/specs/README.md#governance-oriented',
    ),
    (
        'openspec/specs/architecture/spec.md',
        'openspec/specs/README.md#architecture-oriented',
    ),
    (
        'openspec/specs/quality/spec.md',
        'openspec/specs/README.md#quality-oriented',
    ),
    (
        'openspec/specs/agentic/spec.md',
        'openspec/specs/README.md#agentic-oriented',
    ),
    (
        'openspec/decisions/active/0001-open-spec-governance.md',
        'docs/dec/accepted/dec-001-open-spec-governance.md',
    ),
    (
        'openspec/decisions/active/0002-architecture-tooling-structurizr.md',
        'docs/dec/accepted/dec-002-architecture-tooling-structurizr.md',
    ),
    (
        'openspec/decisions/active/0003-architecture-tooling-likec4.md',
        'docs/dec/accepted/dec-003-architecture-tooling-likec4.md',
    ),
    (
        'openspec/decisions/active/0004-architecture-checks-python.md',
        'docs/dec/accepted/dec-004-architecture-checks-python.md',
    ),
    (
        'openspec/decisions/active/0006-enterprise-agentic-control-plane.md',
        'docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md',
    ),
    (
        'openspec/decisions/active/0007-provider-boundary-and-single-master-enforcement.md',
        'docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md',
    ),
    (
        'openspec/decisions/archive/0005-superseded-sdd-tooling-selection.md',
        'docs/dec/archives/dec-005-superseded-sdd-tooling-selection.md',
    ),
    ('openspec/decisions/README.md', 'docs/dec/README.md'),
)

# ============================================================================
# Private Helpers
# ============================================================================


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
    return '\n'.join(['schema: spec-driven', 'created: {0}'.format(created)]) + '\n'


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

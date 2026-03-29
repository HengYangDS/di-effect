"""Task synchronization helpers for OpenSpec archive folders.

Responsibility: detect, render, and synchronize canonical archive task artifacts.
Usage: imported by archive cleanup flows that materialize or repair archive tasks.
Boundary: archive task text normalization only; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo._openspec_archive_common import CHECKBOX_OPEN_RE
from di_effect_tooling.repo._openspec_archive_common import HISTORICAL_NOTE_RE
from di_effect_tooling.repo._openspec_archive_common import PROPOSAL_NAME
from di_effect_tooling.repo._openspec_archive_common import TASKS_NAME
from di_effect_tooling.repo._openspec_archive_common import THEMATIC_BREAK_RE
from di_effect_tooling.repo._openspec_archive_common import _normalize_archive_title
from di_effect_tooling.repo._openspec_archive_common import _resolve_archive_title
from di_effect_tooling.repo._openspec_archive_common import _today_utc
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_change_dirs
from di_effect_tooling.repo.openspec_tasks_status import parse_openspec_tasks_status

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'plan_legacy_archive_tasks_sync',
    'render_legacy_archive_tasks',
    'sync_archive_tasks_status',
]

# ============================================================================
# Public API
# ============================================================================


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


def sync_archive_tasks_status(text: str) -> str:
    """Return archive tasks markdown with a canonical synchronized status block.

    Args:
        text (str): Existing archive task markdown.

    Returns:
        str: Archive task markdown with synchronized archive status lines.
    """
    normalized_text = _mark_archive_tasks_complete(text)
    lines = normalized_text.splitlines()
    note_match = HISTORICAL_NOTE_RE.search(normalized_text)
    status = parse_openspec_tasks_status(normalized_text)
    status_lines = [
        '## Status',
        '',
        '- State: archived',
        '- Progress: {0}/{1} completed'.format(status.checked_count, status.total_count),
        '- Last Updated: {0}'.format(_today_utc()),
    ]
    if note_match is not None:
        status_lines.append(str(note_match.group(0)))
    status_lines.append('')

    status_index = next(
        (index for index, line in enumerate(lines) if line.strip() == '## Status'),
        -1,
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


# ============================================================================
# Private Helpers
# ============================================================================


def _archive_tasks_need_sync(text: str) -> bool:
    """Return whether an archive task file needs its status block synchronized.

    Args:
        text (str): Existing archive task markdown.

    Returns:
        bool: ``True`` when archive status metadata is missing or inconsistent.
    """
    status = parse_openspec_tasks_status(text)
    if not status.has_status_section:
        return True
    if not status.is_archived:
        return True
    if not status.has_progress:
        return True
    if status.checked_count != status.total_count:
        return True
    if status.progress_done != status.total_count or status.progress_total != status.total_count:
        return True
    if not status.has_last_updated:
        return True
    lines = str(text or '').splitlines()
    status_index = next(
        (index for index, line in enumerate(lines) if line.strip() == '## Status'),
        -1,
    )
    if status_index < 0:
        return True
    body_lines = list(lines[_status_block_end_index(lines, status_index) :])
    return _trim_trailing_blank_lines(body_lines) != _trim_trailing_blank_lines(
        _canonical_archive_task_body(body_lines)
    )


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
    while body and _is_thematic_break(body[0]):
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
        if tail and _is_thematic_break(tail[0]):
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


def _is_thematic_break(line: str) -> bool:
    """Return whether a line is any supported markdown thematic break.

    Args:
        line (str): Candidate markdown line.

    Returns:
        bool: True when the line matches the thematic-break pattern.
    """
    return THEMATIC_BREAK_RE.match(str(line or '')) is not None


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

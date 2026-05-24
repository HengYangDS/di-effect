"""OpenSpec tasks status owner.

Responsibility: define, parse, and read normalized tasks.md status metadata and checklist counts.
Usage: import from snapshot readers, archive workflows, and owner-focused tests.
Boundary: one semantic owner for tasks-status behavior; downstream governance surfaces consume this module directly.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from re import Match

from attrs import frozen

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import reject_utf8_bom

# ============================================================================
# Types and Constants
# ============================================================================

_CHECKBOX_DONE_RE = re.compile(r'(?m)^- \[x\]\s*')
_CHECKBOX_TOTAL_RE = re.compile(r'(?m)^- \[[ x]\]\s*')
_PROGRESS_RE = re.compile(r'(?m)^- Progress: (?P<done>\d+)/(?P<total>\d+) completed\s*$')
_STATE_RE = re.compile(r'(?m)^- State: (?P<state>[^\r\n]+)\s*$')
_LAST_UPDATED_RE = re.compile(r'(?m)^- Last Updated: (?P<date>\d{4}-\d{2}-\d{2})\s*$')

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecTasksStatus:
    """Normalized tasks.md status and checklist counts."""

    exists: bool
    has_status_section: bool = False
    has_last_updated: bool = False
    checked_count: int = 0
    total_count: int = 0
    state: str | None = None
    progress_done: int | None = None
    progress_total: int | None = None

    @property
    def state_normalized(self) -> str | None:
        """Return normalized lowercase state text when present."""
        if self.state is None:
            return None
        normalized = str(self.state).strip().lower()
        return normalized or None

    @property
    def has_progress(self) -> bool:
        """Return whether the progress line is present and parsed."""
        return self.progress_done is not None and self.progress_total is not None

    @property
    def has_checklist(self) -> bool:
        """Return whether at least one checklist item exists."""
        return self.total_count > 0

    @property
    def is_archived(self) -> bool:
        """Return whether the normalized state equals `archived`."""
        return self.state_normalized == 'archived'

    @property
    def checklist_is_complete(self) -> bool:
        """Return whether all checklist items are checked."""
        return self.total_count > 0 and self.checked_count == self.total_count

    @property
    def progress_matches_checklist(self) -> bool:
        """Return whether the progress line matches checklist counts."""
        return (
            self.has_progress
            and self.progress_done == self.checked_count
            and self.progress_total == self.total_count
        )

    @property
    def progress_is_complete(self) -> bool:
        """Return whether parsed progress reports full completion."""
        return self.has_progress and self.progress_done == self.progress_total


def parse_openspec_tasks_status(text: str) -> OpenSpecTasksStatus:
    """Parse one OpenSpec tasks markdown payload."""
    content = reject_utf8_bom(str(text or ''), source='OpenSpec tasks status text')
    state_match = _STATE_RE.search(content)
    progress_match = _PROGRESS_RE.search(content)
    last_updated_match = _LAST_UPDATED_RE.search(content)
    return OpenSpecTasksStatus(
        exists=True,
        has_status_section='## Status' in content,
        has_last_updated=last_updated_match is not None,
        checked_count=len(_CHECKBOX_DONE_RE.findall(content)),
        total_count=len(_CHECKBOX_TOTAL_RE.findall(content)),
        state=_optional_group(state_match, 'state'),
        progress_done=_optional_int(progress_match, 'done'),
        progress_total=_optional_int(progress_match, 'total'),
    )


def normalize_openspec_tasks_state(text: str, *, state: str) -> tuple[str, bool]:
    """Normalize an existing OpenSpec tasks state line."""
    content = reject_utf8_bom(str(text or ''), source='OpenSpec tasks status text')
    normalized_state = str(state).strip()
    if not normalized_state:
        msg = 'OpenSpec tasks state must not be empty.'
        raise ValueError(msg)
    normalized, replacements = _STATE_RE.subn(f'- State: {normalized_state}', content, count=1)
    return normalized, replacements > 0 and normalized != content


def read_openspec_tasks_status(tasks_path: Path) -> OpenSpecTasksStatus:
    """Read and parse one OpenSpec tasks file."""
    if not tasks_path.is_file():
        return OpenSpecTasksStatus(exists=False)
    return parse_openspec_tasks_status(read_text(tasks_path, encoding='utf-8'))


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_group(match: Match[str] | None, group: str) -> str | None:
    if match is None:
        return None
    text = str(match.group(group) or '').strip()
    return text or None


def _optional_int(match: Match[str] | None, group: str) -> int | None:
    text = _optional_group(match, group)
    if text is None:
        return None
    return int(text)

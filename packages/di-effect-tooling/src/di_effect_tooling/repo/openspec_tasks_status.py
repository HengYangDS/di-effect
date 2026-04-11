"""Shared OpenSpec tasks.md status parsing helpers.

Responsibility: Parse and normalize tracked OpenSpec task status metadata and checklist counts.
Usage: Import from archive, validation, and maintenance helpers that reason about tasks.md state.
Boundary: Local file reads and pure string parsing only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Match
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecTasksStatus',
    'parse_openspec_tasks_status',
    'read_openspec_tasks_status',
]

# ============================================================================
# Types and Constants
# ============================================================================

_CHECKBOX_DONE_RE = re.compile(r'(?m)^- \[x\] ')
_CHECKBOX_TOTAL_RE = re.compile(r'(?m)^- \[[ x]\] ')
_PROGRESS_RE = re.compile(r'(?m)^- Progress: (?P<done>\d+)/(?P<total>\d+) completed\s*$')
_STATE_RE = re.compile(r'(?m)^- State: (?P<state>[^\r\n]+)\s*$')
_LAST_UPDATED_RE = re.compile(r'(?m)^- Last Updated: (?P<date>\d{4}-\d{2}-\d{2})\s*$')


@frozen(init=False)
class OpenSpecTasksStatus:
    """Normalized tasks.md status and checklist counts.

    Attributes:
        exists (bool): Whether the target tasks file exists.
        has_status_section (bool): Whether `## Status` exists in the markdown text.
        has_last_updated (bool): Whether a `- Last Updated:` status line exists.
        checked_count (int): Number of checked checklist items.
        total_count (int): Number of total checklist items.
        state (Optional[str]): Raw `- State:` value when present.
        progress_done (Optional[int]): Parsed progress numerator when present.
        progress_total (Optional[int]): Parsed progress denominator when present.
    """

    exists: bool
    has_status_section: bool = False
    has_last_updated: bool = False
    checked_count: int = 0
    total_count: int = 0
    state: Optional[str] = None
    progress_done: Optional[int] = None
    progress_total: Optional[int] = None

    def __init__(
        self,
        exists: bool,
        has_status_section: bool = False,
        has_last_updated: bool = False,
        checked_count: int = 0,
        total_count: int = 0,
        state: Optional[str] = None,
        progress_done: Optional[int] = None,
        progress_total: Optional[int] = None,
    ) -> None:
        """Initialize the immutable tasks status payload.

        Args:
            exists (bool): Whether the target tasks file exists.
            has_status_section (bool): Whether `## Status` exists in the markdown text.
            has_last_updated (bool): Whether a `- Last Updated:` status line exists.
            checked_count (int): Number of checked checklist items.
            total_count (int): Number of total checklist items.
            state (Optional[str]): Raw `- State:` value when present.
            progress_done (Optional[int]): Parsed progress numerator when present.
            progress_total (Optional[int]): Parsed progress denominator when present.
        """
        object.__setattr__(self, 'exists', exists)
        object.__setattr__(self, 'has_status_section', has_status_section)
        object.__setattr__(self, 'has_last_updated', has_last_updated)
        object.__setattr__(self, 'checked_count', checked_count)
        object.__setattr__(self, 'total_count', total_count)
        object.__setattr__(self, 'state', state)
        object.__setattr__(self, 'progress_done', progress_done)
        object.__setattr__(self, 'progress_total', progress_total)

    @property
    def state_normalized(self) -> Optional[str]:
        """Return normalized lowercase state text when present.

        Returns:
            Optional[str]: Computed result.
        """
        if self.state is None:
            return None
        normalized = str(self.state).strip().lower()
        return normalized or None

    @property
    def has_progress(self) -> bool:
        """Return whether the progress line is present and parsed.

        Returns:
            bool: Computed result.
        """
        return self.progress_done is not None and self.progress_total is not None

    @property
    def has_checklist(self) -> bool:
        """Return whether at least one checklist item exists.

        Returns:
            bool: Computed result.
        """
        return self.total_count > 0

    @property
    def is_archived(self) -> bool:
        """Return whether the normalized state equals `archived`.

        Returns:
            bool: Computed result.
        """
        return self.state_normalized == 'archived'

    @property
    def checklist_is_complete(self) -> bool:
        """Return whether all checklist items are checked.

        Returns:
            bool: Computed result.
        """
        return self.total_count > 0 and self.checked_count == self.total_count

    @property
    def progress_matches_checklist(self) -> bool:
        """Return whether the progress line matches checklist counts.

        Returns:
            bool: Computed result.
        """
        return (
            self.has_progress
            and self.progress_done == self.checked_count
            and self.progress_total == self.total_count
        )

    @property
    def progress_is_complete(self) -> bool:
        """Return whether parsed progress reports full completion.

        Returns:
            bool: Computed result.
        """
        return self.has_progress and self.progress_done == self.progress_total


# ============================================================================
# Public API
# ============================================================================


def parse_openspec_tasks_status(text: str) -> OpenSpecTasksStatus:
    """Parse one OpenSpec tasks markdown payload.

    Args:
        text (str): Value for `text`.

    Returns:
        OpenSpecTasksStatus: Computed result.
    """
    content = str(text or '')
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


def read_openspec_tasks_status(tasks_path: Path) -> OpenSpecTasksStatus:
    """Read and parse one OpenSpec tasks file.

    Args:
        tasks_path (Path): Value for `tasks_path`.

    Returns:
        OpenSpecTasksStatus: Computed result.
    """
    if not tasks_path.is_file():
        return OpenSpecTasksStatus(exists=False)
    return parse_openspec_tasks_status(
        read_text(tasks_path, encoding='utf-8-sig', errors='replace')
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_group(match: Optional[Match[str]], group: str) -> Optional[str]:
    """Return one stripped regex group when present.

    Args:
        match (Optional[Match[str]]): Value for `match`.
        group (str): Value for `group`.

    Returns:
        Optional[str]: Computed result.
    """
    if match is None:
        return None
    text = str(match.group(group) or '').strip()
    return text or None


def _optional_int(match: Optional[Match[str]], group: str) -> Optional[int]:
    """Return one integer regex group when present.

    Args:
        match (Optional[Match[str]]): Value for `match`.
        group (str): Value for `group`.

    Returns:
        Optional[int]: Computed result.
    """
    text = _optional_group(match, group)
    if text is None:
        return None
    return int(text)

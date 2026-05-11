"""Shared OpenSpec active-change finding types and render helpers.

Responsibility: Model normalized completeness findings for one active OpenSpec change.
Usage: Import from OpenSpec change audit, aggregate, and reporting helpers.
Boundary: Pure value modeling plus slash-path normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_CHANGE_FINDING_ERROR = 'error'
OPENSPEC_CHANGE_FINDING_WARNING = 'warning'
OPENSPEC_CHANGE_FINDING_REQUIRED = 'required'
OPENSPEC_CHANGE_FINDING_PROPOSAL = 'proposal'
OPENSPEC_CHANGE_FINDING_TASKS = 'tasks'
OPENSPEC_CHANGE_FINDING_ADVISORY = 'advisory'

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangeFinding:
    """One normalized completeness finding for an active OpenSpec change."""

    relative_folder: str
    severity: str
    category: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        """Return whether this finding should fail completeness checks."""
        return self.severity == OPENSPEC_CHANGE_FINDING_ERROR

    @property
    def text(self) -> str:
        """Return one stable human-oriented finding line."""
        return f'{self.relative_folder}: {self.message}'


def relative_change_folder(folder: Path) -> str:
    """Return one stable slash-normalized change folder path."""
    parts = folder.parts
    for index, part in enumerate(parts[:-1]):
        if part == 'openspec' and parts[index + 1] == 'changes':
            return normalize_slash_path('/'.join(parts[index:]))
    return normalize_slash_path(str(folder))


def render_change_findings(findings: Tuple[OpenSpecChangeFinding, ...]) -> Tuple[str, ...]:
    """Return stable text lines for change findings."""
    return tuple(finding.text for finding in findings)

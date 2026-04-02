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

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OPENSPEC_CHANGE_FINDING_ADVISORY',
    'OPENSPEC_CHANGE_FINDING_ERROR',
    'OPENSPEC_CHANGE_FINDING_PROPOSAL',
    'OPENSPEC_CHANGE_FINDING_REQUIRED',
    'OPENSPEC_CHANGE_FINDING_TASKS',
    'OPENSPEC_CHANGE_FINDING_WARNING',
    'OpenSpecChangeFinding',
    'relative_change_folder',
    'render_change_findings',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_CHANGE_FINDING_ERROR = 'error'
OPENSPEC_CHANGE_FINDING_WARNING = 'warning'

OPENSPEC_CHANGE_FINDING_REQUIRED = 'required'
OPENSPEC_CHANGE_FINDING_PROPOSAL = 'proposal'
OPENSPEC_CHANGE_FINDING_TASKS = 'tasks'
OPENSPEC_CHANGE_FINDING_ADVISORY = 'advisory'


@frozen
class OpenSpecChangeFinding:
    """One normalized completeness finding for an active OpenSpec change.

    Attributes:
        relative_folder (str): Slash-normalized change folder path.
        severity (str): Finding severity (`error` or `warning`).
        category (str): Stable domain bucket (`required`, `proposal`, `tasks`, `advisory`).
        code (str): Stable machine-oriented finding code.
        message (str): Human-oriented finding detail without folder prefix.
    """

    relative_folder: str
    severity: str
    category: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        """Return whether this finding should fail completeness checks.

        Returns:
            bool: True when the finding severity is `error`.
        """
        return self.severity == OPENSPEC_CHANGE_FINDING_ERROR

    @property
    def text(self) -> str:
        """Return one stable human-oriented finding line.

        Returns:
            str: Rendered `path: message` text.
        """
        return '{0}: {1}'.format(self.relative_folder, self.message)


# ============================================================================
# Public API
# ============================================================================


def relative_change_folder(folder: Path) -> str:
    """Return one stable slash-normalized change folder path.

    Args:
        folder (Path): Active change folder path.

    Returns:
        str: Slash-normalized folder path.
    """
    parts = folder.parts
    for index, part in enumerate(parts[:-1]):
        if part == 'openspec' and parts[index + 1] == 'changes':
            return normalize_slash_path('/'.join(parts[index:]))
    return normalize_slash_path(str(folder))


def render_change_findings(findings: Tuple[OpenSpecChangeFinding, ...]) -> Tuple[str, ...]:
    """Return stable text lines for change findings.

    Args:
        findings (Tuple[OpenSpecChangeFinding, ...]): Findings to render.

    Returns:
        Tuple[str, ...]: Rendered finding lines.
    """
    return tuple(finding.text for finding in findings)

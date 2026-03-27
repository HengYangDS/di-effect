"""Shared OpenSpec spec validation finding types and render helpers.

Responsibility: Model normalized findings for OpenSpec spec layout and content validation.
Usage: Import from OpenSpec spec validators and spec-delta audit helpers.
Boundary: Pure value modeling only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OPENSPEC_SPEC_FINDING_DELTA_SPEC',
    'OPENSPEC_SPEC_FINDING_ERROR',
    'OPENSPEC_SPEC_FINDING_LAYOUT',
    'OPENSPEC_SPEC_FINDING_LIVE_SPEC',
    'OPENSPEC_SPEC_FINDING_REQUIREMENT',
    'OpenSpecSpecFinding',
    'render_spec_findings',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_SPEC_FINDING_ERROR = 'error'
OPENSPEC_SPEC_FINDING_LAYOUT = 'layout'
OPENSPEC_SPEC_FINDING_LIVE_SPEC = 'live_spec'
OPENSPEC_SPEC_FINDING_DELTA_SPEC = 'delta_spec'
OPENSPEC_SPEC_FINDING_REQUIREMENT = 'requirement'


@frozen
class OpenSpecSpecFinding:
    """One normalized OpenSpec spec validation finding.

    Attributes:
        relative_path (str): Repo-relative OpenSpec markdown path.
        severity (str): Finding severity (`error`).
        category (str): Stable domain bucket (`layout`, `live_spec`, `delta_spec`, `requirement`).
        code (str): Stable machine-oriented finding code.
        message (str): Human-oriented finding detail without path prefix.
    """

    relative_path: str
    severity: str
    category: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        """Return whether this finding should fail validation.

        Returns:
            bool: True when the finding severity is `error`.
        """
        return self.severity == OPENSPEC_SPEC_FINDING_ERROR

    @property
    def text(self) -> str:
        """Return one stable human-oriented finding line.

        Returns:
            str: Rendered `path: message` text.
        """
        return '{0}: {1}'.format(self.relative_path, self.message)


# ============================================================================
# Public API
# ============================================================================


def render_spec_findings(findings: Tuple[OpenSpecSpecFinding, ...]) -> Tuple[str, ...]:
    """Return stable text lines for spec validation findings.

    Args:
        findings (Tuple[OpenSpecSpecFinding, ...]): Findings to render.

    Returns:
        Tuple[str, ...]: Rendered finding lines.
    """
    return tuple(finding.text for finding in findings)

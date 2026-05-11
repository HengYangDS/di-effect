"""Shared OpenSpec spec validation finding types and render helpers.

Responsibility: Model normalized findings for OpenSpec spec layout and content validation.
Usage: Import from OpenSpec spec validators and spec-delta audit helpers.
Boundary: Pure value modeling only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_SPEC_FINDING_ERROR = 'error'
OPENSPEC_SPEC_FINDING_LAYOUT = 'layout'
OPENSPEC_SPEC_FINDING_LIVE_SPEC = 'live_spec'
OPENSPEC_SPEC_FINDING_DELTA_SPEC = 'delta_spec'
OPENSPEC_SPEC_FINDING_REQUIREMENT = 'requirement'

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecSpecFinding:
    """One normalized OpenSpec spec validation finding."""

    relative_path: str
    severity: str
    category: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        """Return whether this finding should fail validation."""
        return self.severity == OPENSPEC_SPEC_FINDING_ERROR

    @property
    def text(self) -> str:
        """Return one stable human-oriented finding line."""
        return f'{self.relative_path}: {self.message}'


def render_spec_findings(findings: Tuple[OpenSpecSpecFinding, ...]) -> Tuple[str, ...]:
    """Return stable text lines for spec validation findings."""
    return tuple(finding.text for finding in findings)

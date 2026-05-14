"""Decision-record artifact planning models.

Responsibility: provide shared typed rows for generated ADR/DEC artifact planning.
Usage: imported by decision artifact renderers and reporting surfaces.
Boundary: data shape only; rendering and filesystem mutation stay in concrete artifact modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple

# ============================================================================
# Public API
# ============================================================================


class DecisionArtifactUpdate(NamedTuple):
    """Planned update for one generated decision artifact."""

    path: Path
    before: str
    after: str


class DecisionRecord(NamedTuple):
    """Primary ADR/DEC record fields used by generated artifact renderers."""

    record_id: str
    title: str
    status: str
    decision_version: str
    decision_changed: str
    record_reviewed: str
    path: Path
    text: str
    scope: str
    supersedes: str
    superseded_by: str

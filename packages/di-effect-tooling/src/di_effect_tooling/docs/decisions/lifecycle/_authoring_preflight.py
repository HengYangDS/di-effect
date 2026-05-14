"""Preflight bullets for decision-record lifecycle authoring.

Responsibility: render reusable dry-run guidance for supersede/archive transactions.
Usage: imported by lifecycle authoring commands before emitting transaction plans.
Boundary: report text only; transaction planning and writes stay in authoring/transaction modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS

# ============================================================================
# Public API
# ============================================================================


def authoring_preflight_bullets(
    root: Path,
    artifact_updates: Sequence[object],
) -> List[str]:
    """Return dry-run preflight guidance for decision lifecycle transactions."""
    bullets = [
        'review generated artifact plan before applying the transaction',
        'confirm supersession and archive path changes preserve one current authority path',
    ]
    if artifact_updates:
        bullets.extend(
            'planned derived artifact: {}'.format(
                DECISION_RECORDS.format_path(root, getattr(update, 'path', root))
            )
            for update in artifact_updates
        )
    else:
        bullets.append('no derived artifact changes are planned')
    return bullets

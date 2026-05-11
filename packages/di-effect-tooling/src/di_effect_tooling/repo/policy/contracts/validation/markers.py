"""Marker-presence validation helpers for policy contracts.

Responsibility: validate required marker tokens across preloaded text surfaces.
Usage: import from checks that need declarative source marker contracts.
Boundary: pure validation over provided strings; no filesystem access or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence

from di_effect_core.diagnostics.validation import issue as validation_issue
from di_effect_core.diagnostics.validation import validate_all
from di_effect_tooling.repo.policy.contracts.validation.issues import issue_messages

# ============================================================================
# Public API
# ============================================================================


def collect_required_marker_issues(
    label: str,
    contents: Sequence[str],
    required_markers: Sequence[str],
    *,
    code: str = 'policy-contract.missing-marker',
) -> List[str]:
    """Return missing-marker messages for one marker contract."""
    report = validate_all(
        (
            any(marker in content for content in contents),
            validation_issue(
                f'{label} missing marker: {marker}',
                code=code,
                key=marker,
                meta={'surface': label, 'marker': marker},
            ),
        )
        for marker in required_markers
    )
    return issue_messages(report.issues)

"""DEC metadata and index consistency checks.

Responsibility: configure tooling/process decision-record metadata validation.
Usage: invoked by ``di-effect docs check quality dec-metadata``.
Boundary: DEC rule configuration only; shared runtime lives in docs.quality.decisions.decision_records.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.decisions.decision_records import run_decision_record_metadata
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    require_decision_record_metadata_spec,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run DEC metadata validation over the selected DEC surface."""
    return run_decision_record_metadata(
        args,
        spec=require_decision_record_metadata_spec('DEC'),
        title='DEC metadata',
    )

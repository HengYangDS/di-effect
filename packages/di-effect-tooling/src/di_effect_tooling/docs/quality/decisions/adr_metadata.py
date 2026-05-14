"""ADR metadata and index consistency checks.

Responsibility: configure architecture-decision-record metadata validation.
Usage: invoked by ``di-effect docs check quality adr-metadata``.
Boundary: ADR rule configuration only; shared runtime lives in docs.quality.decisions.decision_records.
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
    """Run ADR metadata validation over the selected ADR surface."""
    return run_decision_record_metadata(
        args,
        spec=require_decision_record_metadata_spec('ADR'),
        title='ADR metadata',
    )

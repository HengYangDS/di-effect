"""ADR/DEC decision-record family contracts.

Responsibility: expose canonical contracts for primary decision-record families.
Usage: imported by ADR/DEC metadata, artifact, code-link, and integrity checks.
Boundary: compatibility projection only; the tracked registry owns concrete family values.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_RECORD_FAMILIES = decision_record_families()
ADR_DECISION_FAMILY = DECISION_RECORD_FAMILIES[0]
DEC_DECISION_FAMILY = DECISION_RECORD_FAMILIES[1]
ADR_METADATA_SPEC = ADR_DECISION_FAMILY.metadata
DEC_METADATA_SPEC = DEC_DECISION_FAMILY.metadata
DECISION_RECORD_METADATA_SPECS = tuple(family.metadata for family in DECISION_RECORD_FAMILIES)

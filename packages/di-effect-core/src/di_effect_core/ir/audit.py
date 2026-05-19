"""Governance audit envelope for execution events.

Responsibility: wrap IR payloads with mandatory provenance and proof fields.
Usage: emit during runtime transitions.
Boundary: immutable governance metadata only.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime

import di_effect_foundation.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class AuditEnvelope:
    """Mandatory governance wrapper for execution events."""

    cas_hash: str
    governance_stage: str
    origin: str
    timestamp: datetime.datetime = attrs.field(factory=lambda: datetime.datetime.now(datetime.UTC))
    metadata: dict[str, object] = attrs.field(factory=dict)

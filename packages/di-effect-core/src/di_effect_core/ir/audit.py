"""Governance audit envelope for execution events.

Responsibility: wrap IR payloads with mandatory provenance and proof fields.
Usage: emit during runtime transitions.
Boundary: immutable governance metadata only.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from typing import Dict
from typing import Optional

from di_effect_compat import attrs

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AuditEnvelope',
]

# ============================================================================
# Models
# ============================================================================


@attrs.frozen(slots=True)
class AuditEnvelope:
    """Mandatory governance wrapper for execution events.

    Attributes:
        cas_hash (str): The Content-Addressable Storage hash of the payload IR.
        governance_stage (str): The transition stage (e.g., 'plan', 'execute', 'verify').
        origin (str): Identity of the agent or runner that produced the event.
        timestamp (datetime.datetime): When the event was captured (UTC).
        metadata (Dict[str, object]): Optional supplemental governance metadata.
    """

    cas_hash: str
    governance_stage: str
    origin: str
    timestamp: datetime.datetime = attrs.field(
        factory=lambda: datetime.datetime.now(datetime.timezone.utc)
    )
    metadata: Dict[str, object] = attrs.field(factory=dict)

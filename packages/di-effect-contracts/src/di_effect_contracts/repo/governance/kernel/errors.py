"""Governance-kernel failure contracts.

Responsibility: define the typed governance failure payload shared by planning and runtime effects.
Usage: import from governance-kernel effects or adapters that return ``Result.failure`` values.
Boundary: failure contract construction only; no subject resolution, planning, IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend

from .normalization import normalize_token_tuple

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceError:
    """Typed governance failure carried in ``Result.failure``."""

    code: str
    message: str
    stage: str = ''
    subject_ids: Tuple[str, ...] = field(factory=tuple, converter=normalize_token_tuple)
    details: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize string fields."""
        object.__setattr__(self, 'code', str(self.code or '').strip())
        object.__setattr__(self, 'message', str(self.message or '').strip())
        object.__setattr__(self, 'stage', str(self.stage or '').strip().lower())


def build_governance_error(
    code: str,
    message: str,
    *,
    stage: str = '',
    subject_ids: object = None,
    details: Optional[Mapping[str, object]] = None,
) -> GovernanceError:
    """Build a normalized governance failure payload."""
    return GovernanceError(
        code=code,
        message=message,
        stage=stage,
        subject_ids=subject_ids or (),
        details=details or {},
    )

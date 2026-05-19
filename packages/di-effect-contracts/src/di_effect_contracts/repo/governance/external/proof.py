"""External governance proof-profile contracts.

Responsibility: model external proof commands and changed-scope strategy.
Usage: import from external governance composition before projecting to transition profiles.
Boundary: proof-profile normalization only; no command execution, proof selection, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.map_backend import MapBackend
from di_effect_foundation.runtime.map_backend import map_backend

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProofProfile:
    """External project proof command and changed-scope profile."""

    proof_set_ids: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    commands: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    changed_scope_strategy: str = ''
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize proof strategy text."""
        object.__setattr__(
            self,
            'changed_scope_strategy',
            normalize_transition_runtime_text(self.changed_scope_strategy),
        )


def build_proof_profile(
    *,
    proof_set_ids: object = None,
    commands: object = None,
    changed_scope_strategy: str = '',
    metadata: Mapping[str, object] | None = None,
) -> ProofProfile:
    """Build one external proof profile."""
    return ProofProfile(
        proof_set_ids=proof_set_ids or (),
        commands=commands or (),
        changed_scope_strategy=changed_scope_strategy,
        metadata=metadata or {},
    )

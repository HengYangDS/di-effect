"""Transition provider membrane contracts.

Responsibility: model the provider boundary for transition runtime profiles and packs.
Usage: import from transition pack planning, execution, and workcell projection surfaces.
Boundary: contract projection only; no provider execution, persistence, mutation, rollback, or IO.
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
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)

# ============================================================================
# Types and Constants
# ============================================================================

PROVIDER_MEMBRANE_SCHEMA_VERSION = 'di-effect.transition-provider-membrane.v1'
LOCAL_FILESYSTEM_RUNTIME_CLOSURE = 'local-filesystem'
LOCAL_FILESYSTEM_EFFECT_LEVELS = ('advise', 'apply')

_PROVIDER_UNSUPPORTED_ACTIONS = (
    'provider_execution',
    'provider_persistence',
    'mutation',
    'rollback',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionProviderMembrane:
    """Provider membrane for one transition runtime boundary."""

    membrane_id: str
    pack_id: str = ''
    rail: str = ''
    effect_level: str = ''
    runtime_closure: str = ''
    provider_execution_supported: bool = False
    provider_persistence_supported: bool = False
    mutation_supported: bool = False
    rollback_supported: bool = False
    proof_execution_supported: bool = False
    evidence_write_supported: bool = False
    chronicle_write_supported: bool = False
    projection_publish_supported: bool = False
    unsupported_actions: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    boundary_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize membrane identity and execution labels."""
        membrane_id = (
            normalize_transition_runtime_text(self.membrane_id) or 'provider-membrane.default'
        )
        object.__setattr__(self, 'membrane_id', membrane_id)
        object.__setattr__(self, 'pack_id', normalize_transition_runtime_text(self.pack_id))
        object.__setattr__(self, 'rail', normalize_transition_runtime_text(self.rail).lower())
        object.__setattr__(
            self,
            'effect_level',
            normalize_transition_runtime_text(self.effect_level).lower(),
        )
        object.__setattr__(
            self,
            'runtime_closure',
            normalize_transition_runtime_text(self.runtime_closure).lower(),
        )

    def to_dict(self) -> dict:
        """Return a JSON-friendly provider membrane projection."""
        return {
            'schema_version': PROVIDER_MEMBRANE_SCHEMA_VERSION,
            'membrane_id': self.membrane_id,
            'pack_id': self.pack_id,
            'rail': self.rail,
            'effect_level': self.effect_level,
            'runtime_closure': self.runtime_closure,
            'status': provider_membrane_status(self),
            'provider_execution_supported': self.provider_execution_supported,
            'provider_persistence_supported': self.provider_persistence_supported,
            'mutation_supported': self.mutation_supported,
            'rollback_supported': self.rollback_supported,
            'proof_execution_supported': self.proof_execution_supported,
            'evidence_write_supported': self.evidence_write_supported,
            'chronicle_write_supported': self.chronicle_write_supported,
            'projection_publish_supported': self.projection_publish_supported,
            'unsupported_actions': list(self.unsupported_actions),
            'boundary_refs': list(self.boundary_refs),
            'metadata': self.metadata.to_dict(),
        }


def build_transition_provider_membrane(
    *,
    pack_id: str = '',
    rail: str = '',
    effect_level: str = '',
    runtime_closure: str = '',
    unsupported_actions: object = None,
    boundary_refs: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> TransitionProviderMembrane:
    """Build one provider membrane for a transition pack/runtime closure."""
    unsupported = _merge_tokens(_PROVIDER_UNSUPPORTED_ACTIONS, unsupported_actions)
    local_filesystem = (
        normalize_transition_runtime_text(effect_level).lower() in LOCAL_FILESYSTEM_EFFECT_LEVELS
        and normalize_transition_runtime_text(runtime_closure).lower()
        == LOCAL_FILESYSTEM_RUNTIME_CLOSURE
    )
    return TransitionProviderMembrane(
        membrane_id=provider_membrane_id(pack_id),
        pack_id=pack_id,
        rail=rail,
        effect_level=effect_level,
        runtime_closure=runtime_closure,
        provider_execution_supported=False,
        provider_persistence_supported=False,
        mutation_supported=False,
        rollback_supported=False,
        proof_execution_supported=local_filesystem,
        evidence_write_supported=local_filesystem,
        chronicle_write_supported=local_filesystem,
        projection_publish_supported=local_filesystem,
        unsupported_actions=unsupported,
        boundary_refs=boundary_refs or (),
        metadata=metadata or {},
    )


def provider_membrane_id(pack_id: str) -> str:
    """Return a stable membrane id for one pack."""
    token = normalize_transition_runtime_text(pack_id) or 'pack.default'
    return f'provider-membrane.{token}'


def provider_membrane_status(membrane: TransitionProviderMembrane) -> str:
    """Return the current provider membrane status label."""
    if (
        membrane.provider_execution_supported
        or membrane.provider_persistence_supported
        or membrane.mutation_supported
        or membrane.rollback_supported
    ):
        return 'provider-enabled'
    if (
        membrane.proof_execution_supported
        or membrane.evidence_write_supported
        or membrane.chronicle_write_supported
        or membrane.projection_publish_supported
    ):
        return 'local-closure-only'
    return 'provider-blocked'


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_tokens(*rows: object) -> Tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in normalize_transition_runtime_tokens(row):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return tuple(values)

"""Terminal architecture record types.

Responsibility: define immutable record classes for terminal IR families and role membranes.
Usage: import concrete records from terminal architecture contract builders and tests.
Boundary: record shape only; no default registry, validation, filesystem, or provider behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

SUPPORT_STATUS_CURRENT_LTS = 'current-lts'
SUPPORT_STATUS_TARGET_DESIGN = 'target-design'
SUPPORT_STATUS_DEFERRED_POST_LTS = 'deferred-post-lts'

# ============================================================================
# Public API
# ============================================================================


@frozen
class TerminalIRFamily:
    """One terminal IR family in the dual-rail kernel taxonomy."""

    family_id: str
    rail: str
    owns: str
    allowed_backends: tuple[str, ...] = field(factory=tuple, converter=tuple)
    forbidden_ownership: tuple[str, ...] = field(factory=tuple, converter=tuple)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly IR-family projection."""
        return {
            'family_id': self.family_id,
            'rail': self.rail,
            'owns': self.owns,
            'allowed_backends': list(self.allowed_backends),
            'forbidden_ownership': list(self.forbidden_ownership),
        }


@frozen
class TerminalRoleMembrane:
    """One selected framework role membrane in the terminal architecture."""

    membrane_id: str
    domain: str
    owner_package: str
    owner_ref: str
    framework: str
    role: str
    role_kind: str
    support_status: str = SUPPORT_STATUS_TARGET_DESIGN
    canonical_inputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    runtime_outputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    proof_obligations: tuple[str, ...] = field(factory=tuple, converter=tuple)
    fallback_path: str = ''
    warm_alternate: str = ''
    cold_exit_substrate: str = ''
    forbidden_ownership: tuple[str, ...] = field(factory=tuple, converter=tuple)
    deletion_test: str = ''
    agent_budget_note: str = ''
    performance_note: str = ''
    promotion_evidence_refs: tuple[str, ...] = field(factory=tuple, converter=tuple)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly role-membrane projection."""
        return {
            'membrane_id': self.membrane_id,
            'domain': self.domain,
            'owner_package': self.owner_package,
            'owner_ref': self.owner_ref,
            'framework': self.framework,
            'role': self.role,
            'role_kind': self.role_kind,
            'support_status': self.support_status,
            'canonical_inputs': list(self.canonical_inputs),
            'runtime_outputs': list(self.runtime_outputs),
            'proof_obligations': list(self.proof_obligations),
            'fallback_path': self.fallback_path,
            'warm_alternate': self.warm_alternate,
            'cold_exit_substrate': self.cold_exit_substrate,
            'forbidden_ownership': list(self.forbidden_ownership),
            'deletion_test': self.deletion_test,
            'agent_budget_note': self.agent_budget_note,
            'performance_note': self.performance_note,
            'promotion_evidence_refs': list(self.promotion_evidence_refs),
        }

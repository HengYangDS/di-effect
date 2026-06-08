"""Package topology convergence contract records.

Responsibility: Validate proposed package moves against the terminal core-grammar migration gate.
Usage: Import from package-governance checks before accepting move, split, merge, or delete slices.
Boundary: Contract validation only; no filesystem mutation, import scanning, or package movement.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from dataclasses import dataclass
from dataclasses import field

# ============================================================================
# Types and Constants
# ============================================================================

_FORBIDDEN_STEADY_STATE_RESIDUE = (
    'forwarding-shell',
    'alias-package',
    'compatibility-wrapper',
    'technology-family-staging-package',
)
_REQUIRED_RUNTIME_ENV_REFS = ('Clock', 'EventBus')

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True)
class PackageTopologyConvergenceRecord:
    """Proof record for one package topology convergence slice."""

    subject_id: str
    current_package: str
    target_package: str
    semantic_authority_surface: str
    contract_or_ir_authority_surface: str
    import_boundary_update: str
    package_metadata_update: str
    proof_command: str
    deletion_target: str
    runtime_behavior: bool = False
    effect_boundary: str | None = None
    injected_environment_refs: tuple[str, ...] = field(default_factory=tuple)
    evidence_boundary: str | None = None
    chronicle_boundary: str | None = None
    steady_state_residue_refs: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly convergence record."""
        return {
            'subject_id': self.subject_id,
            'current_package': self.current_package,
            'target_package': self.target_package,
            'semantic_authority_surface': self.semantic_authority_surface,
            'contract_or_ir_authority_surface': self.contract_or_ir_authority_surface,
            'import_boundary_update': self.import_boundary_update,
            'package_metadata_update': self.package_metadata_update,
            'proof_command': self.proof_command,
            'deletion_target': self.deletion_target,
            'runtime_behavior': self.runtime_behavior,
            'effect_boundary': self.effect_boundary,
            'injected_environment_refs': list(self.injected_environment_refs),
            'evidence_boundary': self.evidence_boundary,
            'chronicle_boundary': self.chronicle_boundary,
            'steady_state_residue_refs': list(self.steady_state_residue_refs),
        }


def validate_package_topology_convergence_record(
    record: PackageTopologyConvergenceRecord,
) -> tuple[str, ...]:
    """Return validation issues for one package topology convergence record."""
    issues = []
    required_values = {
        'subject_id': record.subject_id,
        'current_package': record.current_package,
        'target_package': record.target_package,
        'semantic_authority_surface': record.semantic_authority_surface,
        'contract_or_ir_authority_surface': record.contract_or_ir_authority_surface,
        'import_boundary_update': record.import_boundary_update,
        'package_metadata_update': record.package_metadata_update,
        'proof_command': record.proof_command,
        'deletion_target': record.deletion_target,
    }
    issues.extend(_missing_required_value_issues(required_values))
    if _clean(record.current_package) == _clean(record.target_package):
        issues.append('target_package must differ from current_package for topology convergence')
    if record.runtime_behavior:
        issues.extend(_runtime_boundary_issues(record))
    issues.extend(_steady_state_residue_issues(record.steady_state_residue_refs))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _missing_required_value_issues(values: dict[str, str]) -> tuple[str, ...]:
    return tuple(
        f'{field_name} must be non-empty'
        for field_name, value in values.items()
        if not _clean(value)
    )


def _runtime_boundary_issues(record: PackageTopologyConvergenceRecord) -> tuple[str, ...]:
    issues = []
    if not _clean(record.effect_boundary):
        issues.append('effect_boundary must be set when runtime_behavior is true')
    if not _clean(record.evidence_boundary):
        issues.append('evidence_boundary must be set when runtime_behavior is true')
    if not _clean(record.chronicle_boundary):
        issues.append('chronicle_boundary must be set when runtime_behavior is true')
    env_refs = {_clean(ref) for ref in record.injected_environment_refs}
    issues.extend(
        f'injected_environment_refs must include core {required_ref}'
        for required_ref in _REQUIRED_RUNTIME_ENV_REFS
        if required_ref not in env_refs
    )
    return tuple(issues)


def _steady_state_residue_issues(residue_refs: Sequence[str]) -> tuple[str, ...]:
    residue_tokens = {_clean(ref) for ref in residue_refs}
    return tuple(
        f'steady_state_residue_refs must not include {token!r}'
        for token in _FORBIDDEN_STEADY_STATE_RESIDUE
        if token in residue_tokens
    )


def _clean(value: object) -> str:
    return str(value or '').strip()

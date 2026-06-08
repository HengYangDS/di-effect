"""Tests for package topology convergence contract records."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.package.policy.topology.convergence import (
    PackageTopologyConvergenceRecord,
)
from di_effect_tooling.repo.package.policy.topology.convergence import (
    validate_package_topology_convergence_record,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _record(**overrides: object) -> PackageTopologyConvergenceRecord:
    values = {
        'subject_id': 'governance.policy-runtime',
        'current_package': 'di-effect-tooling',
        'target_package': 'di-effect-governance',
        'semantic_authority_surface': 'di-effect-governance',
        'contract_or_ir_authority_surface': 'GovernancePolicyIR',
        'import_boundary_update': 'package-import-boundary-contract',
        'package_metadata_update': 'package-metadata-policy',
        'proof_command': 'python -m pytest --no-cov tests/unit/di_effect_tooling/repo/package/policy/topology/test_convergence.py',
        'deletion_target': 'old command-local governance dialect',
        **overrides,
    }
    return PackageTopologyConvergenceRecord(**values)


# ============================================================================
# Tests
# ============================================================================


def test_package_topology_convergence_record_accepts_runtime_slice() -> None:
    record = _record(
        runtime_behavior=True,
        effect_boundary='GovernanceEffectProgram',
        injected_environment_refs=('Clock', 'EventBus', 'EvidenceSink'),
        evidence_boundary='EvidenceBundle',
        chronicle_boundary='ChronicleFact',
    )

    assert validate_package_topology_convergence_record(record) == ()
    assert record.to_dict()['injected_environment_refs'] == ['Clock', 'EventBus', 'EvidenceSink']


def test_package_topology_convergence_record_rejects_missing_runtime_boundaries() -> None:
    record = _record(runtime_behavior=True, injected_environment_refs=('Clock',))

    assert validate_package_topology_convergence_record(record) == (
        'effect_boundary must be set when runtime_behavior is true',
        'evidence_boundary must be set when runtime_behavior is true',
        'chronicle_boundary must be set when runtime_behavior is true',
        'injected_environment_refs must include core EventBus',
    )


def test_package_topology_convergence_record_rejects_forwarding_residue() -> None:
    record = _record(steady_state_residue_refs=('forwarding-shell', 'alias-package'))

    assert validate_package_topology_convergence_record(record) == (
        "steady_state_residue_refs must not include 'forwarding-shell'",
        "steady_state_residue_refs must not include 'alias-package'",
    )


def test_package_topology_convergence_record_requires_real_target_package() -> None:
    record = _record(target_package='di-effect-tooling')

    assert validate_package_topology_convergence_record(record) == (
        'target_package must differ from current_package for topology convergence',
    )

"""Tests for shared data-platform role records."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.data.platform_roles import DATA_PLATFORM_ROLE_SCHEMA_VERSION
from di_effect_contracts.repo.data.platform_roles import DATA_ROLE_STAGE_PROMOTED_SUPPORT
from di_effect_contracts.repo.data.platform_roles import DATA_ROLE_STAGE_TARGET_DESIGN
from di_effect_contracts.repo.data.platform_roles import DataPlatformRoleRecord
from di_effect_contracts.repo.data.platform_roles import build_data_platform_role_record
from di_effect_contracts.repo.data.platform_roles import validate_data_platform_role_record
from di_effect_contracts.repo.data.platform_roles import validate_data_platform_role_records

# ============================================================================
# Private Helpers
# ============================================================================


def _record(**overrides: object) -> DataPlatformRoleRecord:
    values = {
        'role_id': ' role.query.ibis-authoring ',
        'scenario': 'local-query-and-analytics',
        'semantic_authority_refs': 'QueryIR',
        'mechanism': ' ibis ',
        'mechanism_role': 'relational authoring front end',
        'support_stage': DATA_ROLE_STAGE_TARGET_DESIGN,
        'ir_refs': (' query-ir ', 'dataset-ir'),
        'authority_refs': ('repo-owned contracts', 'EvidenceBundle'),
        'allowed_outputs': ('ibis expression artifact',),
        'forbidden_ownership': ('semantic-truth', 'dataset-contract-truth'),
        'proof_gates': ('expression-subset-proof',),
        'rejected_simplifications': ('ibis-as-universal-ir',),
        'fallback_path': 'Direct QueryIR remains available.',
        'warm_alternate': 'SQLGlot',
        'cold_exit_substrate': 'QueryIR plus schema contract',
        'agent_budget_note': 'Expose expression refs only.',
        'performance_note': 'Measure render stability.',
        **overrides,
    }
    return build_data_platform_role_record(**values)


# ============================================================================
# Tests
# ============================================================================


def test_data_platform_role_projects_schema_and_normalized_fields() -> None:
    record = _record()

    assert validate_data_platform_role_record(record) == ()
    assert record.to_dict() == {
        'schema_version': DATA_PLATFORM_ROLE_SCHEMA_VERSION,
        'role_id': 'role.query.ibis-authoring',
        'scenario': 'local-query-and-analytics',
        'semantic_authority_refs': 'QueryIR',
        'mechanism': 'ibis',
        'mechanism_role': 'relational authoring front end',
        'support_stage': 'target-design',
        'ir_refs': ['query-ir', 'dataset-ir'],
        'authority_refs': ['repo-owned contracts', 'EvidenceBundle'],
        'allowed_outputs': ['ibis expression artifact'],
        'forbidden_ownership': ['semantic-truth', 'dataset-contract-truth'],
        'proof_gates': ['expression-subset-proof'],
        'rejected_simplifications': ['ibis-as-universal-ir'],
        'fallback_path': 'Direct QueryIR remains available.',
        'warm_alternate': 'SQLGlot',
        'cold_exit_substrate': 'QueryIR plus schema contract',
        'agent_budget_note': 'Expose expression refs only.',
        'performance_note': 'Measure render stability.',
        'promotion_evidence_refs': [],
    }


def test_data_platform_role_rejects_current_support_without_promotion_evidence() -> None:
    record = _record(support_stage=DATA_ROLE_STAGE_PROMOTED_SUPPORT)

    assert validate_data_platform_role_record(record) == (
        'role.query.ibis-authoring current support requires promotion evidence refs',
    )


def test_data_platform_role_rejects_mechanism_truth_claim() -> None:
    record = _record(mechanism_role='semantic-owner for QueryIR')

    assert validate_data_platform_role_record(record) == (
        'role.query.ibis-authoring mechanism role must not claim semantic-owner',
    )


def test_data_platform_role_set_reports_missing_roles_and_mechanisms() -> None:
    record = _record()

    assert validate_data_platform_role_records(
        (record, record),
        required_role_ids=('role.query.ibis-authoring', 'role.carrier.arrow-abi'),
        required_mechanisms=('ibis', 'arrow'),
        missing_label='terminal data-platform roles',
    ) == (
        'duplicate data-platform role: role.query.ibis-authoring',
        'missing terminal data-platform roles: role.carrier.arrow-abi',
        'missing terminal data-platform roles mechanisms: arrow',
    )

"""Tests for terminal architecture agent capsule projection."""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy
from typing import cast

from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    TERMINAL_AGENT_CAPSULE_SCHEMA_VERSION,
)
from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    build_terminal_agent_capsule,
)
from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    validate_terminal_agent_capsule,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    terminal_architecture_contract,
)

# ============================================================================
# Tests
# ============================================================================


def test_terminal_agent_capsule_projects_bounded_contract_context() -> None:
    contract = terminal_architecture_contract()
    payload = build_terminal_agent_capsule(contract)

    assert validate_terminal_agent_capsule(payload, contract=contract) == ()
    assert payload['schema_version'] == TERMINAL_AGENT_CAPSULE_SCHEMA_VERSION
    assert payload['contract_id'] == contract.contract_id
    assert payload['support_claim'] == 'target-agent-capsule-only'
    assert payload['contract_support_claim'] == 'target-contract-only'
    assert payload['public_flow'] == ['Declare', 'Compile', 'Run', 'Prove', 'Evolve']
    assert cast('dict[str, int]', payload['counts']) == {
        'subject_cards': len(contract.subject_cards),
        'ir_families': len(contract.ir_families),
        'role_membranes': len(contract.role_membranes),
        'style_pilots': len(contract.style_pilots),
        'data_platform_roles': len(contract.data_platform_roles),
        'hot_path_proof_packs': len(contract.hot_path_proof_packs),
    }

    subjects = cast('list[dict[str, object]]', payload['subject_cards'])
    subject_ids = {row['subject_id'] for row in subjects}
    assert 'subject.docs.terminal-architecture-blueprint' in subject_ids
    assert 'subject.hot-projection.alpha-matrix-publication' in subject_ids
    assert all('allowed_root_refs' in row for row in subjects)
    assert all('forbidden_context_refs' in row for row in subjects)

    membranes = cast('list[dict[str, object]]', payload['role_membranes'])
    assert {'pants', 'dagger', 'rust', 'zarr'} <= {row['framework'] for row in membranes}
    assert all(row['support_status'] == 'target-design' for row in membranes)
    assert all('deletion_test' in row for row in membranes)

    data_roles = cast('list[dict[str, object]]', payload['data_platform_roles'])
    assert {'ibis', 'pyarrow', 'iceberg', 'delta', 'zarr', 'lance', 'numpy-memmap'} <= {
        row['mechanism'] for row in data_roles
    }
    assert all(row['support_stage'] != 'current-support' for row in data_roles)
    assert all('agent_budget_note' in row for row in data_roles)

    hot_path_rows = cast('list[dict[str, object]]', payload['hot_path_proof_packs'])
    hot_path = hot_path_rows[0]
    assert 'consumer.micro-poc.atomic-manifest' in hot_path['consumer_observation_ids']
    assert 'candidate.zarr-v3.durable-array-store' in hot_path['carrier_candidate_evaluation_ids']
    assert set(cast('list[str]', hot_path['selected_first_hot_carrier_ids'])) == {
        'carrier.raw-memmap',
        'carrier.npy-open-memmap',
    }


def test_terminal_agent_capsule_validation_rejects_count_drift() -> None:
    payload = deepcopy(build_terminal_agent_capsule())
    counts = cast('dict[str, object]', payload['counts'])
    counts['role_membranes'] = -1

    assert validate_terminal_agent_capsule(payload) == (
        'terminal agent capsule role_membranes count mismatch: counts=-1 rows=19',
    )

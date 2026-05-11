"""Tests for ``di_effect_contracts.repo.transitions.contract``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.transitions.contract.build import build_transition_contract
from di_effect_contracts.repo.transitions.contract.build import build_transition_contract_id
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_bool,
)
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_patch,
)
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_snapshot,
)
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_tokens,
)
from di_effect_contracts.repo.transitions.contract.queries import (
    transition_contract_any_compaction_required,
)
from di_effect_contracts.repo.transitions.contract.queries import transition_contract_value_tokens
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_normalize_transition_contract_tokens_deduplicates_and_strips() -> None:
    assert normalize_transition_contract_tokens([' repo.kernel ', '', 'repo.kernel']) == [
        'repo.kernel'
    ]
    assert normalize_transition_contract_tokens('repo.kernel, repo.mcp, repo.kernel') == [
        'repo.kernel',
        'repo.mcp',
    ]


def test_normalize_transition_contract_bool_accepts_common_truthy_tokens() -> None:
    assert normalize_transition_contract_bool(True) is True
    assert normalize_transition_contract_bool('YES') is True
    assert normalize_transition_contract_bool('0') is False


def test_normalize_transition_contract_snapshot_provides_defaults() -> None:
    payload = normalize_transition_contract_snapshot({})

    assert payload == {
        'id': '',
        'stage': '',
        'reuse_decision': '',
        'reuse_decision_source': '',
        'compaction_required': False,
        'subject_ids': [],
        'contract_ids': [],
        'owner_surfaces': [],
        'principle_ids': [],
        'proof_set_ids': [],
        'projection_ids': [],
        'construction_set_ids': [],
        'verbs': [],
        'inscription_refs': [],
    }


def test_normalize_transition_contract_patch_reads_nested_contract_and_namespace() -> None:
    mapping = normalize_transition_contract_patch(
        {
            'transition_contract': {
                'stage': 'COMMIT',
                'reuse_decision': 'Extract',
                'subject_ids': 'repo.kernel, repo.runtime',
            }
        }
    )
    namespace = normalize_transition_contract_patch(
        TestNamespace(
            transition_contract={
                'proof_set_ids': ['spec-deltas'],
                'compaction_required': 'yes',
            }
        )
    )

    assert mapping == {
        'stage': 'commit',
        'reuse_decision': 'extract',
        'subject_ids': ['repo.kernel', 'repo.runtime'],
    }
    assert namespace == {
        'proof_set_ids': ['spec-deltas'],
        'compaction_required': True,
    }


def test_build_transition_contract_derives_id_and_extract_compaction() -> None:
    payload = build_transition_contract(
        stage='commit',
        subject_ids=[' repo.kernel ', 'repo.kernel'],
        contract_ids=['capability-landscape'],
        proof_set_ids=['spec-deltas'],
        reuse_decision='Extract',
        reuse_decision_source='inferred',
        verbs=['Resolve', 'Verify', 'Resolve'],
        inscription_refs=['packages/demo.py', ' packages/demo.py '],
    )

    assert payload == {
        'id': 'transition.commit.repo.kernel',
        'stage': 'commit',
        'subject_ids': ['repo.kernel'],
        'contract_ids': ['capability-landscape'],
        'proof_set_ids': ['spec-deltas'],
        'reuse_decision': 'extract',
        'reuse_decision_source': 'inferred',
        'compaction_required': True,
        'verbs': ['resolve', 'verify'],
        'inscription_refs': ['packages/demo.py'],
    }


def test_build_transition_contract_id_backfills_unresolved_subjects() -> None:
    assert (
        build_transition_contract_id('commit', ['repo.kernel']) == 'transition.commit.repo.kernel'
    )
    assert build_transition_contract_id('commit', []) == 'transition.commit.unresolved'


def test_normalize_transition_contract_rows_builds_missing_ids_and_aggregates_values() -> None:
    rows = normalize_transition_contract_rows(
        [
            {
                'stage': 'COMMIT',
                'subject_ids': ['repo.kernel', 'repo.kernel'],
                'reuse_decision': 'Extract',
                'verbs': ['Resolve', 'Verify', 'Resolve'],
            },
            {
                'id': 'transition.commit.repo.runtime',
                'reuse_decision': 'reuse',
                'compaction_required': False,
                'verbs': ['verify', 'derive'],
            },
        ]
    )

    assert rows == [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'subject_ids': ['repo.kernel'],
            'reuse_decision': 'extract',
            'compaction_required': True,
            'verbs': ['resolve', 'verify'],
        },
        {
            'id': 'transition.commit.repo.runtime',
            'reuse_decision': 'reuse',
            'compaction_required': False,
            'verbs': ['verify', 'derive'],
        },
    ]
    assert transition_contract_value_tokens(rows, key='id') == [
        'transition.commit.repo.kernel',
        'transition.commit.repo.runtime',
    ]
    assert transition_contract_value_tokens(rows, key='verbs') == [
        'resolve',
        'verify',
        'derive',
    ]
    assert transition_contract_any_compaction_required(rows) is True

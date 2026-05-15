"""Tests for dual-rail transition readiness projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.transition_packs.readiness.projection import (
    TRANSITION_READINESS_SCHEMA_VERSION,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_payload,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_summary_lines,
)

# ============================================================================
# Tests
# ============================================================================


def test_transition_readiness_payload_reports_dual_rail_current_lts() -> None:
    payload = transition_readiness_payload()

    assert payload['schema_version'] == TRANSITION_READINESS_SCHEMA_VERSION
    assert payload['scope'] == 'dual-rail-current-lts-readiness'
    assert payload['read_only'] is True
    assert payload['summary']['pack_count'] == 4
    assert payload['summary']['governance_pack_count'] == 1
    assert payload['summary']['capability_pack_count'] == 3
    assert payload['summary']['provider_execution_supported'] is False
    assert payload['summary']['mutation_supported'] is False
    assert 'python>=3.12-topology' in payload['support_boundaries']['target_only']


def test_transition_readiness_pack_rows_are_honest_about_unsupported_actions() -> None:
    payload = transition_readiness_payload(pack_id='data-pipeline')

    assert len(payload['packs']) == 1
    pack = payload['packs'][0]
    assert pack['pack_id'] == 'data-pipeline'
    assert pack['rail'] == 'capability'
    assert pack['current_support']['provider_neutral_plan'] is True
    assert pack['current_support']['local_filesystem_apply'] is True
    assert pack['current_support']['proof_execution'] is True
    assert pack['current_support']['evidence_write'] is True
    assert pack['current_support']['provider_execution'] is False
    assert pack['current_support']['mutation'] is False
    assert pack['provider_membrane']['status'] == 'local-closure-only'
    assert 'provider_execution' in pack['unsupported_actions']
    assert pack['target_boundary']['status'] == 'target-design-not-current-support'


def test_transition_readiness_filters_capability_rail() -> None:
    payload = transition_readiness_payload(rail='capability')

    assert payload['summary']['pack_count'] == 3
    assert {pack['rail'] for pack in payload['packs']} == {'capability'}
    assert {pack['next_slice_id'] for pack in payload['packs']} == {
        'capability-pack-generalization'
    }


def test_transition_readiness_summary_is_compact() -> None:
    lines = transition_readiness_summary_lines(transition_readiness_payload(pack_id='governance'))

    assert lines[0] == 'schema: {}'.format(TRANSITION_READINESS_SCHEMA_VERSION)
    assert lines[3] == 'read_only: true'
    assert lines[4] == 'packs: 1 governance=1 capability=0'
    assert 'unsupported_runtime:' in lines[7]
    assert lines[-1].startswith('- governance [governance] local_apply=true')

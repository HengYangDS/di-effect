"""Tests for transition pack catalog projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.transition_packs.catalog import TRANSITION_PACK_CATALOG_SCHEMA_VERSION
from di_effect_tooling.repo.transition_packs.catalog import TRANSITION_PACK_MENTAL_MODEL
from di_effect_tooling.repo.transition_packs.catalog import iter_transition_pack_entries
from di_effect_tooling.repo.transition_packs.catalog import transition_pack_catalog_payload
from di_effect_tooling.repo.transition_packs.catalog import transition_pack_summary_lines

# ============================================================================
# Tests
# ============================================================================


def test_transition_pack_catalog_lists_current_dual_rail_packs() -> None:
    entries = iter_transition_pack_entries()
    pack_ids = {entry.manifest.pack_id for entry in entries}
    rails = {entry.manifest.rail for entry in entries}

    assert pack_ids == {
        'governance',
        'data-pipeline',
        'orchestration-compiled-source',
        'orchestration-projection',
    }
    assert rails == {'governance', 'capability'}


def test_transition_pack_catalog_payload_is_stable_and_discovery_only() -> None:
    payload = transition_pack_catalog_payload()

    assert payload['schema_version'] == TRANSITION_PACK_CATALOG_SCHEMA_VERSION
    assert payload['mental_model'] == TRANSITION_PACK_MENTAL_MODEL
    assert payload['scope'] == 'discovery-only'
    assert payload['count'] == 4
    for pack in payload['packs']:
        assert pack['pack_id']
        assert pack['rail'] in ('governance', 'capability')
        assert pack['default_mode'] == 'observe'
        assert pack['owner_surfaces']
        assert pack['entrypoint_refs']
        assert pack['limitations']
        assert pack['provider_membrane']['status'] == 'provider-blocked'
        assert pack['provider_membrane']['provider_execution_supported'] is False
        assert pack['provider_membrane']['mutation_supported'] is False
        if pack['rail'] == 'capability':
            assert pack['capability_contract']['contract_id'].startswith(
                'capability-pack-contract.'
            )
            assert pack['capability_contract']['runtime_plan_boundary'] == (
                'provider-neutral-transition-plan'
            )
            assert pack['capability_contract']['authoring_flow']['stages'] == [
                'declare',
                'compose',
                'validate',
                'evidence',
                'lower-runtime-plan',
            ]
            assert pack['capability_contract']['authoring_flow']['runtime_plan_lowering_refs']
        else:
            assert pack['capability_contract'] == {}


def test_transition_pack_catalog_filters_capability_rail() -> None:
    payload = transition_pack_catalog_payload(rail='capability')

    assert payload['count'] == 3
    assert {pack['rail'] for pack in payload['packs']} == {'capability'}
    assert {pack['pack_id'] for pack in payload['packs']} == {
        'data-pipeline',
        'orchestration-compiled-source',
        'orchestration-projection',
    }
    assert {pack['capability_contract']['status'] for pack in payload['packs']} == {
        'current-lts-local-closure'
    }


def test_transition_pack_summary_is_compact() -> None:
    lines = transition_pack_summary_lines(transition_pack_catalog_payload(pack_id='governance'))

    assert lines[0] == f'schema: {TRANSITION_PACK_CATALOG_SCHEMA_VERSION}'
    assert lines[1] == f'model: {TRANSITION_PACK_MENTAL_MODEL}'
    assert lines[2] == 'scope: discovery-only'
    assert lines[3] == 'packs: 1'
    assert lines[4].startswith('- governance [governance] mode=observe')

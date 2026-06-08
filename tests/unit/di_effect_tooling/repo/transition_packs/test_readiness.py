"""Tests for dual-rail transition readiness projection."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from typing import Any
from typing import cast

import pytest

import di_effect_tooling.repo.transition_packs.readiness.cli as readiness_cli
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    TRANSITION_READINESS_SCHEMA_VERSION,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_capsule_payload,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_capsule_summary_lines,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_payload,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_summary_lines,
)

# ============================================================================
# Test Data
# ============================================================================

JsonPayload = Mapping[str, Any]

# ============================================================================
# Private Helpers
# ============================================================================


def _json_payload(value: object) -> JsonPayload:
    assert isinstance(value, MappingABC)
    return cast('JsonPayload', value)


# ============================================================================
# Tests
# ============================================================================


def test_transition_readiness_payload_reports_dual_rail_current_lts() -> None:
    payload = _json_payload(transition_readiness_payload())

    assert payload['schema_version'] == TRANSITION_READINESS_SCHEMA_VERSION
    assert payload['scope'] == 'dual-rail-current-lts-readiness'
    assert payload['read_only'] is True
    assert payload['summary']['pack_count'] == 4
    assert payload['summary']['governance_pack_count'] == 1
    assert payload['summary']['capability_pack_count'] == 3
    assert payload['summary']['provider_execution_supported'] is False
    assert payload['summary']['mutation_supported'] is False
    assert 'python>=3.12-topology' in payload['support_boundaries']['target_only']
    assert payload['support_boundaries']['post_lts_backend_activation']['status'] == (
        'deferred-post-lts'
    )
    assert (
        payload['support_boundaries']['post_lts_backend_activation']['current_lts_support_claim']
        is False
    )


def test_transition_readiness_pack_rows_are_honest_about_unsupported_actions() -> None:
    payload = _json_payload(transition_readiness_payload(pack_id='data-pipeline'))

    assert len(payload['packs']) == 1
    pack = payload['packs'][0]
    assert pack['pack_id'] == 'data-pipeline'
    assert pack['rail'] == 'capability'
    assert pack['current_support']['provider_neutral_plan'] is True
    assert pack['current_support']['local_filesystem_observe_advise'] is True
    assert pack['current_support']['local_filesystem_apply'] is True
    assert pack['current_support']['proof_execution'] is True
    assert pack['current_support']['evidence_write'] is True
    assert pack['current_support']['provider_execution'] is False
    assert pack['current_support']['mutation'] is False
    assert pack['provider_membrane']['status'] == 'local-closure-only'
    assert pack['capability_contract']['contract_id'] == ('capability-pack-contract.data-pipeline')
    assert pack['capability_contract']['authoring_contract']['required_profile_fields'] == [
        'profile_id',
        'rail',
        'pack_id',
        'subject_refs',
    ]
    assert pack['capability_contract']['authoring_flow']['runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]
    assert 'provider_execution' in pack['unsupported_actions']
    assert pack['target_boundary']['status'] == 'target-design-not-current-support'


def test_transition_readiness_filters_capability_rail() -> None:
    payload = _json_payload(transition_readiness_payload(rail='capability'))

    assert payload['summary']['pack_count'] == 3
    assert {pack['rail'] for pack in payload['packs']} == {'capability'}
    assert {pack['next_slice_id'] for pack in payload['packs']} == {
        'capability-pack-generalization'
    }


def test_transition_readiness_summary_is_compact() -> None:
    lines = transition_readiness_summary_lines(transition_readiness_payload(pack_id='governance'))

    assert lines[0] == f'schema: {TRANSITION_READINESS_SCHEMA_VERSION}'
    assert lines[3] == 'read_only: true'
    assert lines[4] == 'packs: 1 governance=1 capability=0'
    assert 'unsupported_runtime:' in lines[7]
    assert lines[-1].startswith('- governance [governance] local_apply=true')


def test_transition_readiness_capsule_selects_default_next_slice() -> None:
    capsule = _json_payload(transition_readiness_capsule_payload())

    assert capsule['schema_version'] == TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION
    assert capsule['scope'] == 'dual-rail-next-slice-capsule'
    assert capsule['status'] == 'ready'
    assert capsule['read_only'] is True
    assert capsule['selected_slice']['slice_id'] == 'mutation-gate-promotion'
    assert capsule['selected_slice']['implementation_status'] == 'landed-current-lts-gated'
    assert (
        'tests/unit/di_effect_tooling/repo/transition_packs/test_mutation_preflight.py'
        in (capsule['selected_slice']['evidence_refs'])
    )
    assert capsule['current_state']['pack_count'] == 4
    assert capsule['next_action']['kind'] == 'inspect-landed-slice-evidence'
    assert capsule['next_action']['autocontinue_allowed'] is True
    assert len(capsule['pack_refs']) == 4
    assert 'provider_execution' in capsule['blocked_runtime_actions']


def test_transition_readiness_capsule_selects_capability_slice() -> None:
    capsule = _json_payload(transition_readiness_capsule_payload(rail='capability'))

    assert capsule['status'] == 'ready'
    assert capsule['selected_slice']['slice_id'] == 'capability-pack-generalization'
    assert capsule['selected_slice']['implementation_status'] == (
        'landed-current-lts-authoring-contract'
    )
    assert 'openspec/specs/data-platform/spec.md' in capsule['selected_slice']['evidence_refs']
    assert capsule['current_state']['governance_pack_count'] == 0
    assert capsule['current_state']['capability_pack_count'] == 3
    assert capsule['current_state']['post_lts_backend_activation']['status'] == (
        'deferred-post-lts'
    )
    assert {row['rail'] for row in capsule['pack_refs']} == {'capability'}
    assert {row['runtime_plan_boundary'] for row in capsule['pack_refs']} == {
        'provider-neutral-transition-plan'
    }
    assert {row['capability_contract_id'] for row in capsule['pack_refs']} == {
        'capability-pack-contract.data-pipeline',
        'capability-pack-contract.orchestration-compiled-source',
        'capability-pack-contract.orchestration-projection',
    }
    assert {tuple(row['authoring_required']) for row in capsule['pack_refs']} == {
        ('profile_id', 'rail', 'pack_id', 'subject_refs')
    }
    assert {tuple(row['authoring_stages']) for row in capsule['pack_refs']} == {
        ('declare', 'compose', 'validate', 'evidence', 'lower-runtime-plan')
    }
    assert all(row['runtime_plan_lowering_refs'] for row in capsule['pack_refs'])
    assert {row['runtime_plan_registry_status'] for row in capsule['pack_refs']} == {
        'current-lts-provider-neutral'
    }
    assert all(row['runtime_plan_registry_refs'] for row in capsule['pack_refs'])
    assert all('runtime-plan' in row['composition_graph_nodes'] for row in capsule['pack_refs'])
    assert all(
        'runtime-plan -> downstream-boundary' in row['composition_graph_edges']
        for row in capsule['pack_refs']
    )


def test_transition_readiness_capsule_summary_is_bounded() -> None:
    lines = transition_readiness_capsule_summary_lines(
        transition_readiness_capsule_payload(slice_id='mutation-gate-promotion')
    )

    assert lines[0] == f'schema: {TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION}'
    assert lines[1] == 'scope: dual-rail-next-slice-capsule'
    assert lines[3] == 'slice: mutation-gate-promotion rail=governance'
    assert 'unsupported_runtime:' in lines[5]
    assert lines[-1].startswith('next_action: promote mutation only after coordination')


def test_transition_readiness_cli_emits_capsule_json(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = readiness_cli.main(
        ['--capsule', '--slice', 'capability-pack-generalization', '--output', 'json']
    )

    assert exit_code == 0
    payload = _json_payload(json.loads(capsys.readouterr().out))
    assert payload['schema_version'] == TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION
    assert payload['selected_slice']['slice_id'] == 'capability-pack-generalization'


def test_transition_readiness_cli_returns_nonzero_for_unknown_slice(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = readiness_cli.main(['--capsule', '--slice', 'missing', '--output', 'json'])

    assert exit_code == 1
    payload = _json_payload(json.loads(capsys.readouterr().out))
    assert payload['status'] == 'warning'
    assert payload['selected_slice'] == {}

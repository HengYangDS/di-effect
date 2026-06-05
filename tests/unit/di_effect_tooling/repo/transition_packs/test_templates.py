"""Tests for transition profile template rendering."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.transition_packs.template_cli as template_cli
from di_effect_tooling.repo.transition_packs.explain import explain_profile_path
from di_effect_tooling.repo.transition_packs.templates import (
    TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION,
)
from di_effect_tooling.repo.transition_packs.templates import build_transition_profile_template
from di_effect_tooling.repo.transition_packs.templates import (
    transition_profile_template_summary_lines,
)
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_build_transition_profile_template_uses_pack_manifest() -> None:
    payload = build_transition_profile_template(
        pack_id='data-pipeline',
        profile_id='quant-pipeline',
        subject_refs=['pipeline.quant.factor_model'],
        proof_set_ids=['pipeline-unit'],
        command_refs=['pytest tests/pipeline'],
        evidence_sink_refs=['var/evidence/pipeline'],
    )

    assert payload['profile_id'] == 'quant-pipeline'
    assert payload['rail'] == 'capability'
    assert payload['pack_id'] == 'data-pipeline'
    assert payload['mode'] == 'observe'
    assert payload['root_refs'] == ['.']
    assert payload['subject_refs'] == ['pipeline.quant.factor_model']
    assert payload['proof_set_ids'] == ['pipeline-unit']
    assert payload['command_refs'] == ['pytest tests/pipeline']
    assert payload['evidence_sink_refs'] == ['var/evidence/pipeline']
    assert payload['metadata']['pack.id'] == 'data-pipeline'
    assert payload['metadata']['capability.contract_id'] == (
        'capability-pack-contract.data-pipeline'
    )
    assert payload['metadata']['capability.runtime_plan_boundary'] == (
        'provider-neutral-transition-plan'
    )
    assert payload['metadata']['capability.authoring_stages'] == [
        'declare',
        'compose',
        'validate',
        'evidence',
        'lower-runtime-plan',
    ]
    assert payload['metadata']['capability.runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]
    assert payload['metadata']['capability.required_profile_fields'] == [
        'profile_id',
        'rail',
        'pack_id',
        'subject_refs',
    ]
    assert payload['metadata']['scenario.id'] == 'generic'
    assert payload['metadata']['template.schema_version'] == (
        TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION
    )


def test_transition_profile_template_is_explainable(tmp_path: Path) -> None:
    profile_path = tmp_path / 'profile.json'
    write_json_mapping_file(
        profile_path,
        build_transition_profile_template(
            pack_id='data-pipeline',
            subject_refs=['pipeline.quant.factor_model'],
            proof_set_ids=['pipeline-unit'],
            command_refs=['pytest tests/pipeline'],
        ),
    )

    payload = explain_profile_path(profile_path)

    assert payload['status'] == 'ready'
    assert payload['profile_kind'] == 'transition-profile'
    assert payload['selected']['pack_id'] == 'data-pipeline'


def test_transition_profile_template_summary_is_compact() -> None:
    lines = transition_profile_template_summary_lines(
        build_transition_profile_template(pack_id='governance')
    )

    assert lines[0] == f'schema: {TRANSITION_PROFILE_TEMPLATE_SCHEMA_VERSION}'
    assert 'scenario: generic' in lines
    assert 'pack: governance' in lines
    assert 'contract: -' in lines
    assert 'profile: profile.governance rail=governance mode=observe' in lines


def test_transition_profile_template_summary_names_capability_contract() -> None:
    lines = transition_profile_template_summary_lines(
        build_transition_profile_template(pack_id='data-pipeline')
    )

    assert 'contract: capability-pack-contract.data-pipeline' in lines


def test_transition_profile_template_can_select_unique_rail_pack() -> None:
    payload = build_transition_profile_template(rail='governance')

    assert payload['pack_id'] == 'governance'
    assert payload['metadata']['pack.id'] == 'governance'


def test_build_transition_profile_template_rejects_unknown_pack() -> None:
    with pytest.raises(ValueError, match='unknown transition pack'):
        build_transition_profile_template(pack_id='missing')


def test_transition_profile_template_quant_data_platform_scenario() -> None:
    payload = build_transition_profile_template(scenario='quant-data-platform')

    assert payload['profile_id'] == 'profile.quant-data-platform'
    assert payload['rail'] == 'capability'
    assert payload['pack_id'] == 'data-pipeline'
    assert payload['subject_refs'] == ['pipeline.quant.factor_model']
    assert payload['proof_set_ids'] == [
        'pipeline-contract-smoke',
        'pipeline-runtime-plan-smoke',
    ]
    assert payload['command_refs'] == [
        './di-effect test run --fast '
        'tests/unit/di_effect_data/pipeline/plan/test_pipeline_runtime_plans.py '
        'tests/unit/di_effect_orchestration/test_compiled_runtime_plans.py'
    ]
    assert payload['evidence_sink_refs'] == ['var/evidence/quant-data-platform']
    assert payload['metadata']['scenario.id'] == 'quant-data-platform'
    assert payload['metadata']['scenario.runtime_closure'] == 'local-filesystem'
    assert payload['metadata']['scenario.target_domain'] == 'quant-data-platform'
    assert payload['metadata']['scenario.capability_domain'] == 'quant-data-platform'
    assert payload['metadata']['scenario.data_temporality'] == 'mixed-planning'
    assert payload['metadata']['scenario.adapter_gate'] == 'future-provider-adapter-required'
    assert payload['metadata']['scenario.agentic_context_surface'] == 'transition-workcell-capsule'
    assert payload['metadata']['scenario.target_engine_execution'] == 'unsupported-current-lts'
    assert payload['metadata']['capability.runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]
    assert (
        'target data engines remain downstream' in payload['metadata']['scenario.current_support']
    )


def test_transition_profile_template_quant_research_workcell_scenario() -> None:
    payload = build_transition_profile_template(scenario='quant-research-workcell')

    assert payload['profile_id'] == 'profile.quant-research-workcell'
    assert payload['rail'] == 'capability'
    assert payload['pack_id'] == 'data-pipeline'
    assert payload['subject_refs'] == [
        'pipeline.quant.dataset',
        'pipeline.quant.feature_set',
        'pipeline.quant.backtest',
    ]
    assert payload['proof_set_ids'] == ['quant-research-workcell-smoke']
    assert payload['command_refs'] == [
        './di-effect repo transition profile-template '
        '--scenario quant-research-workcell --output json'
    ]
    assert payload['evidence_sink_refs'] == ['var/evidence/quant-research-workcell']
    assert payload['metadata']['scenario.id'] == 'quant-research-workcell'
    assert payload['metadata']['scenario.data_temporality'] == 'research-workcell'
    assert payload['metadata']['scenario.current_lts_execution'] == (
        'local proof/evidence closure only'
    )
    assert payload['metadata']['scenario.target_engine_execution'] == 'unsupported-current-lts'


def test_transition_profile_template_quant_specific_scenario() -> None:
    payload = build_transition_profile_template(scenario='quant-minute-bars')

    assert payload['profile_id'] == 'profile.quant-minute-bars'
    assert payload['rail'] == 'capability'
    assert payload['pack_id'] == 'data-pipeline'
    assert payload['subject_refs'] == ['pipeline.a_share_minute_bars']
    assert payload['proof_set_ids'] == ['quant-minute-bars-example']
    assert payload['command_refs'] == [
        'di-effect repo workflow examples --example examples/data_platform/quant/minute_bars.py'
    ]
    assert payload['evidence_sink_refs'] == ['var/evidence/quant-minute-bars']
    assert payload['metadata']['scenario.id'] == 'quant-minute-bars'
    assert payload['metadata']['scenario.target_domain'] == 'quant-data-platform'
    assert payload['metadata']['scenario.data_temporality'] == 'minute'
    assert payload['metadata']['scenario.agentic_context_surface'] == 'transition-workcell-capsule'
    assert (
        'target data engines remain downstream' in (payload['metadata']['scenario.current_support'])
    )


def test_transition_profile_template_external_project_scenario() -> None:
    payload = build_transition_profile_template(scenario='external-project')

    assert payload['profile_id'] == 'profile.external-project'
    assert payload['rail'] == 'governance'
    assert payload['pack_id'] == 'governance'
    assert payload['subject_refs'] == ['project.external']
    assert payload['proof_set_ids'] == ['external-runtime-smoke']
    assert payload['metadata']['scenario.id'] == 'external-project'


def test_transition_profile_template_cli_emits_json(capsys: object) -> None:
    exit_code = template_cli.main(
        [
            '--pack',
            'data-pipeline',
            '--profile-id',
            'quant-pipeline',
            '--subject',
            'pipeline.quant.factor_model',
            '--proof',
            'pipeline-unit',
            '--command',
            'pytest tests/pipeline',
        ]
    )

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['profile_id'] == 'quant-pipeline'
    assert payload['metadata']['pack.id'] == 'data-pipeline'


def test_transition_profile_template_cli_accepts_scenario(capsys: object) -> None:
    exit_code = template_cli.main(['--scenario', 'quant-data-platform'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['pack_id'] == 'data-pipeline'
    assert payload['metadata']['scenario.id'] == 'quant-data-platform'


def test_transition_profile_template_cli_reports_missing_pack(capsys: object) -> None:
    exit_code = template_cli.main(['--pack', 'missing'])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert captured.out == ''
    assert 'unknown transition pack: missing' in captured.err

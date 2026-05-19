"""Tests for transition profile explanation projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.transition_packs.profile_cli as profile_cli
from di_effect_tooling.repo.transition_packs.explain import (
    TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION,
)
from di_effect_tooling.repo.transition_packs.explain import explain_external_governance_profile_path
from di_effect_tooling.repo.transition_packs.explain import explain_profile_path
from di_effect_tooling.repo.transition_packs.explain import transition_profile_explain_summary_lines
from di_effect_tooling.repo.transition_packs.profile_flow.check_cli import profile_check_payload
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_profile(tmp_path: Path, *, intervention: str = 'observe') -> Path:
    profile_path = tmp_path / 'governance-profile.json'
    write_json_mapping_file(
        profile_path,
        {
            'project': {
                'profile_id': 'quant-fixture',
                'repo_kind': 'python',
                'root_refs': ['.'],
                'command_surfaces': ['pytest'],
            },
            'subjects': {
                'subject_ids': ['project.quant.model'],
                'owner_surfaces': ['src/model.py'],
            },
            'policy': {
                'mode': 'observe',
                'allowed_interventions': [intervention],
            },
            'proof': {
                'proof_set_ids': ['unit'],
                'commands': ['pytest'],
            },
            'evidence_sink': {
                'sink_id': 'local-json',
                'kind': 'local',
                'refs': ['var/evidence'],
            },
        },
    )
    return profile_path


def _write_transition_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'transition-profile.json'
    write_json_mapping_file(
        profile_path,
        {
            'profile_id': 'quant-pipeline',
            'rail': 'capability',
            'mode': 'observe',
            'root_refs': ['.'],
            'subject_refs': ['pipeline.quant.factor_model'],
            'proof_set_ids': ['pipeline-unit'],
            'command_refs': ['pytest tests/pipeline'],
            'evidence_sink_refs': ['var/evidence/pipeline'],
            'allowed_interventions': ['observe'],
        },
    )
    return profile_path


def _write_minimal_capability_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'minimal-capability-profile.json'
    write_json_mapping_file(
        profile_path,
        {
            'profile_id': 'minimal-pipeline',
            'rail': 'capability',
            'pack_id': 'data-pipeline',
            'mode': 'observe',
            'subject_refs': ['pipeline.minimal'],
        },
    )
    return profile_path


def _write_subjectless_capability_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'subjectless-capability-profile.json'
    write_json_mapping_file(
        profile_path,
        {
            'profile_id': 'subjectless-pipeline',
            'rail': 'capability',
            'pack_id': 'data-pipeline',
            'mode': 'observe',
        },
    )
    return profile_path


# ============================================================================
# Tests
# ============================================================================


def test_explain_external_governance_profile_path_is_static_gate_a_payload(
    tmp_path: Path,
) -> None:
    profile_path = _write_profile(tmp_path)

    payload = explain_external_governance_profile_path(profile_path)

    assert payload['schema_version'] == TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION
    assert payload['scope'] == 'static-analysis-only'
    assert payload['profile_kind'] == 'external-governance'
    assert payload['status'] == 'ready'
    assert payload['selected'] == {
        'rail': 'governance',
        'pack_id': 'governance',
        'mode': 'observe',
        'profile_id': 'quant-fixture',
        'subject_refs': ['project.quant.model'],
    }
    assert payload['runtime_posture']['will_execute_proofs'] is False
    assert payload['runtime_posture']['will_write_evidence'] is False
    assert payload['runtime_posture']['will_mutate'] is False
    assert 'mutation' in payload['runtime_posture']['unsupported_actions']
    assert payload['next_actions'][-1].endswith('--effect-level apply --filesystem-runtime')
    assert payload['profile']['command_refs'] == ['pytest']
    assert payload['profile']['evidence_sink_refs'] == ['var/evidence']


def test_explain_external_governance_profile_reports_unsupported_intervention(
    tmp_path: Path,
) -> None:
    profile_path = _write_profile(tmp_path, intervention='auto')

    payload = explain_external_governance_profile_path(profile_path)

    assert payload['status'] == 'warning'
    assert payload['diagnostics']['unsupported_interventions'] == ['auto']
    assert 'unsupported interventions declared: auto' in payload['diagnostics']['warnings']


def test_transition_profile_explain_summary_is_compact(tmp_path: Path) -> None:
    lines = transition_profile_explain_summary_lines(
        explain_external_governance_profile_path(_write_profile(tmp_path))
    )

    assert lines[0] == f'schema: {TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION}'
    assert 'status: ready' in lines
    assert 'profile: quant-fixture rail=governance mode=observe' in lines
    assert 'pack: governance' in lines
    assert 'subjects: project.quant.model' in lines


def test_profile_explain_cli_emits_json(tmp_path: Path, capsys: object) -> None:
    exit_code = profile_cli.main(['--profile', str(_write_profile(tmp_path)), '--output', 'json'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['schema_version'] == TRANSITION_PROFILE_EXPLAIN_SCHEMA_VERSION
    assert payload['selected']['pack_id'] == 'governance'


def test_profile_explain_cli_strict_fails_on_warnings(
    tmp_path: Path,
    capsys: object,
) -> None:
    exit_code = profile_cli.main(
        ['--profile', str(_write_profile(tmp_path, intervention='block')), '--strict']
    )

    assert exit_code == 1
    assert 'status: warning' in capsys.readouterr().out


def test_explain_shared_capability_transition_profile_selects_pack(tmp_path: Path) -> None:
    payload = explain_profile_path(_write_transition_profile(tmp_path), pack_id='data-pipeline')

    assert payload['profile_kind'] == 'transition-profile'
    assert payload['status'] == 'ready'
    assert payload['selected'] == {
        'rail': 'capability',
        'pack_id': 'data-pipeline',
        'mode': 'observe',
        'profile_id': 'quant-pipeline',
        'subject_refs': ['pipeline.quant.factor_model'],
    }
    assert payload['pack']['rail'] == 'capability'
    assert payload['pack']['contract_ids'] == ['pipeline-ir']
    assert payload['runtime_posture']['will_execute_proofs'] is False
    assert payload['runtime_posture']['will_mutate'] is False
    assert payload['capability_contract']['contract_id'] == (
        'capability-pack-contract.data-pipeline'
    )


def test_explain_shared_capability_profile_uses_contract_required_fields(
    tmp_path: Path,
) -> None:
    payload = explain_profile_path(_write_minimal_capability_profile(tmp_path))

    assert payload['status'] == 'ready'
    assert payload['diagnostics']['warnings'] == []
    diagnostics_contract = payload['diagnostics']['capability_contract']
    assert diagnostics_contract['contract_id'] == 'capability-pack-contract.data-pipeline'
    assert diagnostics_contract['runtime_plan_boundary'] == 'provider-neutral-transition-plan'
    assert diagnostics_contract['required_profile_fields'] == [
        'profile_id',
        'rail',
        'pack_id',
        'subject_refs',
    ]
    assert diagnostics_contract['runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]
    assert diagnostics_contract['authoring_stages'] == [
        'declare',
        'compose',
        'validate',
        'evidence',
        'lower-runtime-plan',
    ]
    check_payload = profile_check_payload(payload)
    assert check_payload['status'] == 'ready'
    assert check_payload['capability_contract']['contract_id'] == (
        'capability-pack-contract.data-pipeline'
    )
    assert check_payload['capability_contract']['runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]


def test_explain_shared_capability_profile_reports_missing_contract_field(
    tmp_path: Path,
) -> None:
    payload = explain_profile_path(_write_subjectless_capability_profile(tmp_path))

    assert payload['status'] == 'warning'
    warnings = payload['diagnostics']['warnings']
    assert warnings == ['profile missing required capability field: subject_refs']
    assert 'profile has no proof set ids' not in warnings
    assert 'profile has no command refs' not in warnings


def test_explain_shared_capability_transition_profile_reports_ambiguous_pack(
    tmp_path: Path,
) -> None:
    payload = explain_profile_path(_write_transition_profile(tmp_path))

    assert payload['status'] == 'warning'
    assert payload['selected']['pack_id'] == ''
    assert payload['pack'] == {}
    assert payload['diagnostics']['pack_selection']['ambiguous'] is True
    assert 'pass --pack' in payload['diagnostics']['warnings'][0]


def test_profile_explain_cli_handles_shared_transition_profile(
    tmp_path: Path,
    capsys: object,
) -> None:
    exit_code = profile_cli.main(
        [
            '--profile',
            str(_write_transition_profile(tmp_path)),
            '--kind',
            'transition-profile',
            '--pack',
            'data-pipeline',
            '--output',
            'json',
        ]
    )

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['profile_kind'] == 'transition-profile'
    assert payload['selected']['pack_id'] == 'data-pipeline'


def test_profile_explain_cli_strict_fails_on_ambiguous_shared_profile(
    tmp_path: Path,
    capsys: object,
) -> None:
    exit_code = profile_cli.main(
        [
            '--profile',
            str(_write_transition_profile(tmp_path)),
            '--kind',
            'transition-profile',
            '--strict',
        ]
    )

    assert exit_code == 1
    assert 'multiple packs match rail capability' in capsys.readouterr().out

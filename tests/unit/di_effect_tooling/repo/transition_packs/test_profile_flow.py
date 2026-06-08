"""Tests for transition profile check, planning, and controlled run flow."""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Any
from typing import cast

import pytest

import di_effect_tooling.repo.transition_packs.profile_flow.check_cli as check_cli
import di_effect_tooling.repo.transition_packs.profile_flow.mutation.cli as preflight_cli
import di_effect_tooling.repo.transition_packs.profile_flow.plan_cli as plan_cli
import di_effect_tooling.repo.transition_packs.profile_flow.run_cli as run_cli
import di_effect_tooling.repo.transition_packs.profile_flow.workcell.cli as workcell_cli
from di_effect_contracts.repo.transitions.runtime.context.profiles import coerce_transition_profile
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    build_transition_execution_envelope,
)
from di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight import (
    build_transition_mutation_preflight_path,
)
from di_effect_tooling.repo.transition_packs.profile_flow.planning import (
    build_transition_plan_result,
)
from di_effect_tooling.repo.transition_packs.profile_flow.running import run_transition_profile_path
from di_effect_tooling.repo.transition_packs.profile_flow.running import transition_context_capsule
from di_effect_tooling.repo.transition_packs.profile_flow.running import (
    transition_context_capsule_summary_lines,
)
from di_effect_tooling.repo.transition_packs.profile_flow.selection import select_transition_pack
from di_effect_tooling.repo.transition_packs.profile_flow.workcell.advice import (
    transition_advice_card,
)
from di_effect_tooling.repo.transition_packs.profile_flow.workcell.advice import (
    transition_advice_summary_lines,
)
from di_effect_tooling.repo.transition_packs.templates import build_transition_profile_template
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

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


def _write_ready_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'profile.json'
    write_json_mapping_file(
        profile_path,
        dict(
            build_transition_profile_template(
                pack_id='data-pipeline',
                profile_id='quant-pipeline',
                subject_refs=['pipeline.quant.factor_model'],
                proof_set_ids=['pipeline-unit'],
                command_refs=['pytest tests/pipeline'],
                evidence_sink_refs=['var/evidence/pipeline'],
            )
        ),
    )
    return profile_path


def _write_local_apply_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'local-apply-profile.json'
    write_json_mapping_file(
        profile_path,
        dict(
            build_transition_profile_template(
                pack_id='data-pipeline',
                profile_id='quant-pipeline',
                root_refs=['.'],
                subject_refs=['pipeline.quant.factor_model'],
                proof_set_ids=['pipeline-unit'],
                command_refs=[f'{sys.executable} -c "print(123)"'],
                evidence_sink_refs=['var/evidence/local-transition'],
            )
        ),
    )
    return profile_path


def _write_quant_data_platform_apply_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'quant-data-platform-profile.json'
    write_json_mapping_file(
        profile_path,
        dict(
            build_transition_profile_template(
                scenario='quant-data-platform',
                proof_set_ids=['quant-data-platform-smoke'],
                command_refs=[f'{sys.executable} -c "print(123)"'],
                evidence_sink_refs=['var/evidence/quant-data-platform'],
            )
        ),
    )
    return profile_path


def _write_quant_research_workcell_apply_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'quant-research-workcell-profile.json'
    write_json_mapping_file(
        profile_path,
        dict(
            build_transition_profile_template(
                scenario='quant-research-workcell',
                command_refs=[f'{sys.executable} -c "print(456)"'],
            )
        ),
    )
    return profile_path


def _write_external_governance_profile(tmp_path: Path) -> Path:
    project_root = tmp_path / 'external_project'
    source_dir = project_root / 'src'
    source_dir.mkdir(parents=True)
    (source_dir / 'model.py').write_text('VALUE = 1\n', encoding='utf-8')
    profile_path = project_root / 'governance-profile.json'
    write_json_mapping_file(
        profile_path,
        {
            'project': {
                'profile_id': 'external-quant',
                'repo_kind': 'python',
                'root_refs': ['.'],
                'command_surfaces': [f'{sys.executable} -c "print(123)"'],
            },
            'subjects': {
                'subject_ids': ['project.quant.model'],
                'owner_surfaces': ['src'],
            },
            'policy': {
                'mode': 'observe',
                'allowed_interventions': ['observe', 'advise'],
            },
            'proof': {
                'proof_set_ids': ['unit'],
                'commands': [f'{sys.executable} -c "print(123)"'],
            },
            'evidence_sink': {
                'sink_id': 'local-json',
                'kind': 'local',
                'refs': ['var/evidence/external-transition'],
            },
        },
    )
    return profile_path


def _write_ambiguous_profile(tmp_path: Path) -> Path:
    profile_path = tmp_path / 'ambiguous.json'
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
            'allowed_interventions': ['observe'],
        },
    )
    return profile_path


# ============================================================================
# Tests
# ============================================================================


def test_select_transition_pack_uses_profile_pack_id(tmp_path: Path) -> None:
    profile_path = _write_ready_profile(tmp_path)
    payload = _json_payload(load_json_mapping_file(profile_path))

    selection = _json_payload(select_transition_pack(profile=coerce_transition_profile(payload)))

    assert selection['pack'].pack_id == 'data-pipeline'
    assert selection['pack_selection']['requested_pack_id'] == 'data-pipeline'


def test_profile_check_cli_returns_zero_for_ready_profile(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = check_cli.main(['--profile', str(_write_ready_profile(tmp_path))])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'status: ready' in output
    assert 'pack=data-pipeline' in output


def test_profile_check_cli_returns_nonzero_for_ambiguous_profile(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = check_cli.main(['--profile', str(_write_ambiguous_profile(tmp_path))])

    assert exit_code == 1
    assert 'multiple packs match rail capability' in capsys.readouterr().out


def test_transition_plan_payload_builds_provider_neutral_plan(tmp_path: Path) -> None:
    raw_payload, plan = build_transition_plan_result(_write_ready_profile(tmp_path))
    payload = _json_payload(raw_payload)

    assert plan is not None
    assert payload['status'] == 'ready'
    assert payload['selected']['pack_id'] == 'data-pipeline'
    assert payload['plan']['pack_id'] == 'data-pipeline'
    assert payload['plan']['transition_contract']['stage'] == 'compile'
    assert payload['plan']['transition_contract']['contract_ids'] == ['pipeline-ir']
    assert payload['runtime_posture']['will_execute_proofs'] is False
    assert payload['runtime_posture']['will_execute_provider'] is False
    assert payload['runtime_posture']['supported_effect_levels'] == ['dry-run', 'advise', 'apply']
    assert payload['next_actions'][-1].endswith('--effect-level apply --filesystem-runtime')


def test_transition_plan_cli_emits_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = plan_cli.main(
        ['--profile', str(_write_ready_profile(tmp_path)), '--output', 'json']
    )

    assert exit_code == 0
    payload = _json_payload(parse_json_mapping_text(capsys.readouterr().out))
    assert payload['plan']['pack_id'] == 'data-pipeline'


def test_controlled_transition_run_payload_is_side_effect_free(tmp_path: Path) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_ready_profile(tmp_path),
            mode='advise',
            effect_level='advise',
        )
    )

    assert payload['status'] == 'succeeded'
    assert payload['selected']['mode'] == 'advise'
    assert payload['effect_level'] == 'advise'
    assert payload['execution']['status'] == 'succeeded'
    assert payload['run']['status'] == 'succeeded'
    assert payload['outcome']['status'] == 'succeeded'
    assert payload['runtime_posture']['supported_effect_levels'] == ['dry-run', 'advise', 'apply']
    assert payload['runtime_posture']['did_execute_proofs'] is False
    assert payload['runtime_posture']['did_execute_provider'] is False
    assert payload['runtime_posture']['did_mutate'] is False
    assert payload['provider_membrane']['status'] == 'provider-blocked'
    assert payload['provider_membrane']['mutation_supported'] is False
    assert payload['mutation_preflight']['status'] == 'blocked'


def test_transition_execution_envelope_blocks_apply_without_explicit_runtime(
    tmp_path: Path,
) -> None:
    raw_plan_payload, _plan = build_transition_plan_result(_write_ready_profile(tmp_path))
    plan_payload = _json_payload(raw_plan_payload)

    envelope = _json_payload(
        build_transition_execution_envelope(plan_payload, effect_level='apply')
    )

    assert envelope['status'] == 'blocked'
    assert envelope['effect_level'] == 'apply'
    assert envelope['transaction']['status'] == 'blocked'
    assert envelope['side_effects']['will_proof'] is False
    assert envelope['side_effects']['did_proof'] is False
    assert envelope['diagnostics']['blocked_reasons'] == [
        'apply requires explicit local filesystem runtime'
    ]


def test_controlled_transition_run_blocks_apply_by_default(tmp_path: Path) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_ready_profile(tmp_path),
            effect_level='apply',
        )
    )

    assert payload['status'] == 'blocked'
    assert payload['run']['status'] == 'blocked'
    assert payload['outcome']['status'] == 'blocked'
    assert payload['execution']['transaction']['status'] == 'blocked'


def test_controlled_transition_run_local_filesystem_apply_writes_evidence(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_local_apply_profile(tmp_path),
            effect_level='apply',
            filesystem_runtime=True,
        )
    )

    assert payload['status'] == 'succeeded'
    assert payload['runtime_closure'] == 'local-filesystem'
    assert payload['transition_workcell']['rail'] == 'capability'
    assert payload['transition_workcell']['runtime_closure'] == 'local-filesystem'
    assert payload['transition_workcell']['provider_membrane']['status'] == ('local-closure-only')
    assert payload['transition_workcell']['semantics']['state_did_scan'] is True
    assert payload['transition_workcell']['semantics']['advice_did_run'] is True
    assert payload['transition_workcell']['semantics']['proof_did_run'] is True
    assert payload['transition_workcell']['semantics']['mutation_did_run'] is False
    state_refs = payload['transition_workcell']['state_refs']
    advice_refs = payload['transition_workcell']['advice_refs']
    assert len(state_refs) == 1
    assert len(advice_refs) == 1
    assert Path(state_refs[0]).parent.name == 'state'
    assert Path(advice_refs[0]).parent.name == 'advice'
    assert Path(state_refs[0]).exists()
    assert Path(advice_refs[0]).exists()
    context_refs = payload['transition_context_refs']
    assert len(context_refs['workcell_refs']) == 1
    assert len(context_refs['capsule_refs']) == 1
    workcell_ref = Path(context_refs['workcell_refs'][0])
    capsule_ref = Path(context_refs['capsule_refs'][0])
    assert workcell_ref.parent.name == 'workcells'
    assert capsule_ref.parent.name == 'capsules'
    assert workcell_ref.exists()
    assert capsule_ref.exists()
    assert payload['local_runtime']['workcell_refs'] == context_refs['workcell_refs']
    assert payload['local_runtime']['capsule_refs'] == context_refs['capsule_refs']
    persisted_workcell = _json_payload(load_json_mapping_file(workcell_ref))
    persisted_capsule = _json_payload(load_json_mapping_file(capsule_ref))
    assert persisted_workcell['schema_version'] == 'di-effect.transition-workcell.v1'
    assert persisted_workcell['state_refs'] == state_refs
    assert persisted_capsule['schema_version'] == 'di-effect.transition-context-capsule.v1'
    assert persisted_capsule['deep_context_refs']['workcell_refs'] == context_refs['workcell_refs']
    assert payload['execution']['side_effects']['will_proof'] is True
    assert payload['execution']['side_effects']['will_provider'] is False
    assert payload['runtime_posture']['did_scan_state'] is True
    assert payload['runtime_posture']['did_produce_advice'] is True
    assert payload['runtime_posture']['did_execute_proofs'] is True
    assert payload['runtime_posture']['did_execute_provider'] is False
    assert payload['runtime_posture']['did_write_evidence'] is True
    assert payload['runtime_posture']['did_write_chronicle'] is True
    assert payload['runtime_posture']['did_publish_projection'] is True
    assert payload['runtime_posture']['did_mutate'] is False
    assert payload['provider_membrane']['proof_execution_supported'] is True
    assert payload['provider_membrane']['provider_execution_supported'] is False
    assert payload['mutation_preflight']['status'] == 'blocked'
    evidence_refs = payload['outcome']['evidence_bundle']['evidence_refs']
    assert len(evidence_refs) == 6
    assert {Path(ref).parent.name for ref in evidence_refs} == {
        'state',
        'advice',
        'proofs',
        'bundles',
        'chronicle',
        'projections',
    }
    for ref in evidence_refs:
        assert Path(ref).exists()


def test_controlled_transition_run_local_filesystem_advise_writes_adapter_refs(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_local_apply_profile(tmp_path),
            mode='advise',
            effect_level='advise',
            filesystem_runtime=True,
        )
    )

    assert payload['status'] == 'succeeded'
    assert payload['effect_level'] == 'advise'
    assert payload['runtime_closure'] == 'local-filesystem'
    assert payload['selected']['mode'] == 'advise'
    assert payload['execution']['diagnostics']['message'] == (
        'advise transaction passed the local filesystem observe/advise boundary'
    )
    assert payload['execution']['side_effects']['will_proof'] is True
    assert payload['execution']['side_effects']['will_provider'] is False
    assert payload['provider_membrane']['status'] == 'local-closure-only'
    assert payload['provider_membrane']['provider_execution_supported'] is False
    assert payload['provider_membrane']['proof_execution_supported'] is True
    assert payload['transition_workcell']['provider_membrane']['status'] == 'local-closure-only'
    assert payload['transition_workcell']['semantics']['state_did_scan'] is True
    assert payload['transition_workcell']['semantics']['advice_did_run'] is True
    assert payload['transition_workcell']['semantics']['proof_did_run'] is True
    assert payload['transition_workcell']['semantics']['mutation_did_run'] is False
    context_refs = payload['transition_context_refs']
    assert len(context_refs['workcell_refs']) == 1
    assert len(context_refs['capsule_refs']) == 1
    assert payload['local_runtime']['workcell_refs'] == context_refs['workcell_refs']
    assert payload['runtime_posture']['did_scan_state'] is True
    assert payload['runtime_posture']['did_produce_advice'] is True
    assert payload['runtime_posture']['did_execute_proofs'] is True
    assert payload['runtime_posture']['did_execute_provider'] is False
    assert payload['runtime_posture']['did_write_evidence'] is True
    assert payload['runtime_posture']['did_write_chronicle'] is True
    assert payload['runtime_posture']['did_publish_projection'] is True
    assert payload['runtime_posture']['did_mutate'] is False
    evidence_refs = payload['outcome']['evidence_bundle']['evidence_refs']
    assert len(evidence_refs) == 6
    assert {Path(ref).parent.name for ref in evidence_refs} == {
        'state',
        'advice',
        'proofs',
        'bundles',
        'chronicle',
        'projections',
    }
    assert payload['outcome']['chronicle_event']['event'] == 'transition.local.advise'
    assert payload['outcome']['evidence_bundle']['summary'] == (
        'local filesystem transition advise evidence'
    )
    for ref in evidence_refs:
        assert Path(ref).exists()


def test_external_governance_profile_transition_run_can_apply_local_runtime(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_external_governance_profile(tmp_path),
            kind='external-governance',
            effect_level='apply',
            filesystem_runtime=True,
        )
    )

    assert payload['status'] == 'succeeded'
    assert payload['selected']['rail'] == 'governance'
    assert payload['selected']['pack_id'] == 'governance'
    assert payload['selected']['profile_id'] == 'external-quant'
    assert payload['runtime_posture']['did_execute_proofs'] is True
    assert payload['runtime_posture']['did_scan_state'] is True
    assert payload['runtime_posture']['did_produce_advice'] is True
    assert payload['runtime_posture']['did_write_evidence'] is True
    assert payload['runtime_posture']['did_write_chronicle'] is True
    assert payload['runtime_posture']['did_publish_projection'] is True
    assert payload['runtime_posture']['did_mutate'] is False
    for ref in payload['outcome']['evidence_bundle']['evidence_refs']:
        assert Path(ref).exists()


def test_quant_data_platform_profile_runs_local_apply_without_target_backend(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_quant_data_platform_apply_profile(tmp_path),
            effect_level='apply',
            filesystem_runtime=True,
        )
    )

    profile_metadata = payload['plan_payload']['profile']['metadata']

    assert payload['status'] == 'succeeded'
    assert payload['selected']['rail'] == 'capability'
    assert payload['selected']['pack_id'] == 'data-pipeline'
    assert payload['selected']['subject_refs'] == ['pipeline.quant.factor_model']
    assert payload['plan']['proof_set_ids'] == ['quant-data-platform-smoke']
    assert profile_metadata['scenario.id'] == 'quant-data-platform'
    assert profile_metadata['scenario.target_engine_execution'] == 'unsupported-current-lts'
    assert profile_metadata['capability.runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]
    assert payload['runtime_posture']['did_execute_proofs'] is True
    assert payload['runtime_posture']['did_write_evidence'] is True
    assert payload['runtime_posture']['did_execute_provider'] is False
    assert payload['runtime_posture']['did_mutate'] is False
    assert payload['provider_membrane']['provider_execution_supported'] is False
    assert payload['transition_workcell']['semantics']['proof_did_run'] is True
    assert payload['transition_workcell']['semantics']['mutation_did_run'] is False
    for ref in payload['outcome']['evidence_bundle']['evidence_refs']:
        assert Path(ref).exists()


def test_quant_data_platform_profile_runs_local_advise_with_advice_card(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_quant_data_platform_apply_profile(tmp_path),
            effect_level='advise',
            filesystem_runtime=True,
        )
    )

    card = _json_payload(transition_advice_card(payload))
    profile_metadata = payload['plan_payload']['profile']['metadata']

    assert payload['status'] == 'succeeded'
    assert payload['runtime_posture']['did_scan_state'] is True
    assert payload['runtime_posture']['did_produce_advice'] is True
    assert payload['runtime_posture']['did_execute_provider'] is False
    assert payload['runtime_posture']['did_mutate'] is False
    assert payload['provider_membrane']['provider_execution_supported'] is False
    assert profile_metadata['scenario.target_engine_execution'] == 'unsupported-current-lts'
    assert profile_metadata['capability.runtime_plan_lowering_refs'] == [
        'di_effect_data.pipeline.plan.runtime_plans.build_pipeline_runtime_plan'
    ]
    assert card['status'] == 'ready'
    assert card['rail'] == 'capability'
    assert card['pack_id'] == 'data-pipeline'
    assert card['action_row_count'] > 0
    assert card['next_action']['evidence_anchor']
    for ref in payload['transition_workcell']['advice_refs']:
        assert Path(ref).exists()


def test_quant_research_workcell_profile_closes_local_evidence_only(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        run_transition_profile_path(
            _write_quant_research_workcell_apply_profile(tmp_path),
            effect_level='apply',
            filesystem_runtime=True,
        )
    )

    profile_metadata = payload['plan_payload']['profile']['metadata']

    assert payload['status'] == 'succeeded'
    assert payload['selected']['subject_refs'] == [
        'pipeline.quant.dataset',
        'pipeline.quant.feature_set',
        'pipeline.quant.backtest',
    ]
    assert payload['plan']['proof_set_ids'] == ['quant-research-workcell-smoke']
    assert profile_metadata['scenario.id'] == 'quant-research-workcell'
    assert profile_metadata['scenario.data_temporality'] == 'research-workcell'
    assert profile_metadata['scenario.current_lts_execution'] == (
        'local proof/evidence closure only'
    )
    assert profile_metadata['scenario.target_engine_execution'] == 'unsupported-current-lts'
    assert payload['runtime_posture']['did_execute_proofs'] is True
    assert payload['runtime_posture']['did_write_evidence'] is True
    assert payload['runtime_posture']['did_execute_provider'] is False
    assert payload['runtime_posture']['did_mutate'] is False
    assert payload['provider_membrane']['provider_execution_supported'] is False
    for ref in payload['outcome']['evidence_bundle']['evidence_refs']:
        assert Path(ref).exists()


def test_controlled_transition_run_cli_emits_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = run_cli.main(['--profile', str(_write_ready_profile(tmp_path))])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'status: succeeded' in output
    assert 'effect_level: dry-run' in output
    assert 'transaction: succeeded' in output
    assert 'mutation_preflight: blocked' in output
    assert 'side_effects: proof=false provider=false' in output


def test_transition_workcell_cli_emits_compact_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = workcell_cli.main(
        ['--profile', str(_write_ready_profile(tmp_path)), '--output', 'json']
    )

    assert exit_code == 0
    payload = _json_payload(parse_json_mapping_text(capsys.readouterr().out))
    assert payload['schema_version'] == 'di-effect.transition-workcell.v1'
    assert payload['profile_id'] == 'quant-pipeline'
    assert payload['provider_membrane']['status'] == 'provider-blocked'
    assert payload['provider_membrane']['mutation_supported'] is False
    assert payload['semantics']['mutation_did_run'] is False


def test_transition_context_capsule_projects_workcell_for_agent_handoff(
    tmp_path: Path,
) -> None:
    run_payload = _json_payload(
        run_transition_profile_path(
            _write_ready_profile(tmp_path),
            mode='advise',
            effect_level='advise',
        )
    )

    capsule = _json_payload(transition_context_capsule(run_payload))

    assert capsule['schema_version'] == 'di-effect.transition-context-capsule.v1'
    assert capsule['scope'] == 'transition-agent-context-capsule'
    assert capsule['rail'] == 'capability'
    assert capsule['pack_id'] == 'data-pipeline'
    assert capsule['profile_id'] == 'quant-pipeline'
    assert capsule['subject_refs'] == ['pipeline.quant.factor_model']
    assert capsule['contract_refs'] == ['pipeline-ir']
    assert capsule['state_refs'] == []
    assert capsule['advice_refs'] == []
    assert capsule['provider_membrane']['status'] == 'provider-blocked'
    assert capsule['provider_membrane']['mutation_supported'] is False
    assert capsule['semantics']['mutation_did_run'] is False
    assert capsule['mutation_gate']['status'] == 'blocked'
    assert capsule['next_action']['kind'] == 'continue'


def test_transition_context_capsule_projects_observe_advise_refs(
    tmp_path: Path,
) -> None:
    run_payload = _json_payload(
        run_transition_profile_path(
            _write_local_apply_profile(tmp_path),
            effect_level='apply',
            filesystem_runtime=True,
        )
    )

    capsule = _json_payload(transition_context_capsule(run_payload))

    workcell = run_payload['transition_workcell']
    assert capsule['state_refs'] == workcell['state_refs']
    assert capsule['advice_refs'] == workcell['advice_refs']
    assert (
        capsule['deep_context_refs']['workcell_refs']
        == run_payload['transition_context_refs']['workcell_refs']
    )
    assert (
        capsule['deep_context_refs']['capsule_refs']
        == run_payload['transition_context_refs']['capsule_refs']
    )
    assert len(capsule['state_refs']) == 1
    assert len(capsule['advice_refs']) == 1
    assert 'context_refs: workcell=1 capsule=1' in transition_context_capsule_summary_lines(
        run_payload
    )
    assert 'observe_advise_refs: state=1 advice=1' in transition_context_capsule_summary_lines(
        run_payload
    )


def test_transition_advice_card_reads_actionable_advice_refs(
    tmp_path: Path,
) -> None:
    run_payload = _json_payload(
        run_transition_profile_path(
            _write_local_apply_profile(tmp_path),
            effect_level='apply',
            filesystem_runtime=True,
        )
    )

    card = _json_payload(transition_advice_card(run_payload))

    advice_refs = run_payload['transition_workcell']['advice_refs']
    assert card['schema_version'] == 'di-effect.transition-advice-card.v1'
    assert card['status'] == 'ready'
    assert card['advice_refs'] == advice_refs
    assert card['advice_ref_count'] == 1
    assert card['action_row_count'] == 2
    assert card['omitted_action_rows'] == 0
    assert card['next_action']['kind'] == 'replay-local-proof-command'
    assert card['next_action']['next_command']
    assert card['next_action']['requires_human'] is True
    assert card['next_action']['autocontinue_allowed'] is False
    assert card['rows'][0]['advice_ref'] == advice_refs[0]
    assert card['rows'][0]['evidence_anchor']
    assert 'provider_execution' in card['rows'][0]['unsupported_actions']
    assert 'next_action: Replay the declared local proof command before escalation.' in (
        transition_advice_summary_lines(run_payload)
    )


def test_transition_workcell_cli_can_emit_capsule_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = workcell_cli.main(
        [
            '--profile',
            str(_write_ready_profile(tmp_path)),
            '--capsule',
            '--output',
            'json',
        ]
    )

    assert exit_code == 0
    payload = _json_payload(parse_json_mapping_text(capsys.readouterr().out))
    assert payload['schema_version'] == 'di-effect.transition-context-capsule.v1'
    assert payload['profile_id'] == 'quant-pipeline'
    assert payload['provider_membrane']['status'] == 'provider-blocked'


def test_transition_workcell_cli_can_emit_apply_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = workcell_cli.main(
        [
            '--profile',
            str(_write_local_apply_profile(tmp_path)),
            '--effect-level',
            'apply',
            '--filesystem-runtime',
        ]
    )

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'schema: di-effect.transition-workcell.v1' in output
    assert 'observe_advise: state=true advice=true' in output
    assert 'observe_advise_refs: state=1 advice=1' in output
    assert 'provider_membrane: status=local-closure-only' in output
    assert 'side_effects: proof=true provider=false evidence=true' in output


def test_transition_workcell_cli_can_emit_advice_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = workcell_cli.main(
        [
            '--profile',
            str(_write_local_apply_profile(tmp_path)),
            '--effect-level',
            'apply',
            '--filesystem-runtime',
            '--advice',
        ]
    )

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'schema: di-effect.transition-advice-card.v1' in output
    assert 'status: ready' in output
    assert 'advice_refs: 1 unreadable=0' in output
    assert 'action_rows: 2 omitted=0' in output
    assert 'next_action: Replay the declared local proof command before escalation.' in output
    assert 'human_confirmation: true' in output


def test_transition_mutation_preflight_is_fail_closed(
    tmp_path: Path,
) -> None:
    payload = _json_payload(
        build_transition_mutation_preflight_path(
            _write_local_apply_profile(tmp_path),
            filesystem_runtime=True,
        )
    )

    assert payload['schema_version'] == 'di-effect.transition-mutation-preflight.v1'
    assert payload['status'] == 'blocked'
    assert payload['effect_level'] == 'apply'
    assert payload['runtime_closure'] == 'local-filesystem'
    assert payload['mutation_supported'] is False
    assert payload['mutation_executed'] is False
    assert payload['provider_execution_supported'] is False
    assert payload['provider_membrane']['status'] == 'local-closure-only'
    assert 'mutation unsupported by selected provider membrane' in payload['blockers']
    assert 'rollback evidence gate missing' in payload['blockers']


def test_transition_mutation_preflight_cli_allows_blocked_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = preflight_cli.main(
        [
            '--profile',
            str(_write_ready_profile(tmp_path)),
            '--allow-blocked',
        ]
    )

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'schema: di-effect.transition-mutation-preflight.v1' in output
    assert 'status: blocked' in output
    assert 'mutation: supported=False executed=False' in output


def test_controlled_transition_run_cli_returns_nonzero_for_blocked_apply(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = run_cli.main(
        ['--profile', str(_write_ready_profile(tmp_path)), '--effect-level', 'apply']
    )

    assert exit_code == 1
    assert 'status: blocked' in capsys.readouterr().out


def test_controlled_transition_run_cli_can_allow_blocked_apply(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = run_cli.main(
        [
            '--profile',
            str(_write_ready_profile(tmp_path)),
            '--effect-level',
            'apply',
            '--allow-blocked',
        ]
    )

    assert exit_code == 0
    assert 'status: blocked' in capsys.readouterr().out


def test_controlled_transition_run_cli_can_apply_with_filesystem_runtime(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = run_cli.main(
        [
            '--profile',
            str(_write_local_apply_profile(tmp_path)),
            '--effect-level',
            'apply',
            '--filesystem-runtime',
        ]
    )

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'status: succeeded' in output
    assert 'runtime_closure: local-filesystem' in output
    assert 'context_refs: workcell=1 capsule=1' in output
    assert 'state=true advice=true' in output
    assert 'side_effects: proof=true provider=false evidence=true chronicle=true' in output


def test_controlled_transition_run_cli_can_advise_with_filesystem_runtime(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = run_cli.main(
        [
            '--profile',
            str(_write_local_apply_profile(tmp_path)),
            '--mode',
            'advise',
            '--effect-level',
            'advise',
            '--filesystem-runtime',
        ]
    )

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'status: succeeded' in output
    assert 'effect_level: advise' in output
    assert 'runtime_closure: local-filesystem' in output
    assert 'context_refs: workcell=1 capsule=1' in output
    assert 'state=true advice=true' in output
    assert 'side_effects: proof=true provider=false evidence=true chronicle=true' in output

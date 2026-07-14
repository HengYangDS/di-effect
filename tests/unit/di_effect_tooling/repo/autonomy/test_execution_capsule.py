"""Tests for the global autonomy execution capsule."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.autonomy.execution_capsule as module
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_payload(*, state: str = 'clear') -> object:
    return {
        'schema_version': 'di-effect.autonomy-coordination-status.v1',
        'current': {
            'branch': 'dev',
            'head': 'abc1234',
            'dirty': False,
        },
        'worktrees': {
            'count': 3,
            'visible_count': 3,
        },
        'openspec': {
            'active_change_count': 0,
        },
        'longrun': {
            'status': 'missing',
            'active_phase_id': '',
        },
        'bounded_history': {
            'status': 'bounded',
            'archive_refs': ['openspec/changes/archive'],
        },
        'attention': {
            'state': state,
            'reason': 'dirty-peer-worktree' if state == 'attention-required' else '',
            'next_action': (
                'resolve dirty peer worktree before shared-state mutation'
                if state == 'attention-required'
                else ''
            ),
        },
    }


def _readiness_payload(
    *,
    rail: str,
    slice_id: str,
    implementation_status: str = '',
) -> object:
    return {
        'schema_version': 'di-effect.transition-readiness-capsule.v1',
        'status': 'ready',
        'selected_slice': {
            'slice_id': slice_id,
            'rail': rail,
            'summary': f'continue {slice_id}',
            'implementation_status': implementation_status,
            'requires': ['proof'],
            'promotes': ['runtime'],
            'evidence_refs': ['openspec/specs/kernel/spec.md'] if implementation_status else [],
            'blocker_refs': ['target-backend-execution'] if implementation_status else [],
        },
        'current_state': {
            'pack_count': 1,
            'mutation_supported': False,
            'provider_execution_supported': False,
        },
        'next_action': {
            'summary': f'implement {slice_id}',
        },
        'blocked_runtime_actions': ['mutation'],
        'target_only': ['python>=3.12-topology'],
    }


def _python312_epoch_payload(*, state: str = 'activation-required') -> object:
    blockers = (
        []
        if state == 'active'
        else [
            {
                'gate': 'root-default-python',
                'reason': 'root default interpreter is not Python 3.12',
                'evidence_ref': 'pyproject.toml',
            }
        ]
    )
    return {
        'schema_version': 'di-effect.python312-epoch-readiness.v1',
        'target_epoch': {
            'id': 'python-312',
            'minimum_python': '3.12',
            'status': state,
            'current_lts_floor': 'python-312',
        },
        'epoch_switch': {
            'status': 'completed' if state == 'active' else 'pending',
        },
        'root_python_policy': {
            'min': '3.12',
            'default': '3.12',
        },
        'package_python_floors': {
            'packages_below_target_count': 0,
            'packages_at_target_count': 15,
        },
        'activation_blockers': blockers,
        'next_action': {
            'kind': (
                'open-post-lts-target-topology'
                if state == 'active'
                else 'open-python312-epoch-transition'
            ),
            'summary': (
                'open governed post-LTS target topology'
                if state == 'active'
                else 'open a governed Python 3.12 epoch transition'
            ),
            'autocontinue_allowed': True,
            'requires_human': False,
        },
        'validation_commands': [
            './di-effect repo epoch python312-readiness --output summary',
        ],
    }


def _promotion_readiness_payload() -> object:
    return {
        'schema_version': 'di-effect.autonomy-promotion-readiness.v1',
        'status': 'blocked',
        'stage': 'publication',
        'promotion_ready': False,
        'blocking_gates': ['strict-readiness-checks-not-run'],
        'required_actions': [
            'di-effect repo autonomy promotion-readiness --run-checks --strict',
        ],
        'artifact_graph': [{'artifact_id': 'docos-control'}],
        'evidence_refs': [],
        'host_env': {
            'ready': True,
            'command_ready': True,
            'requirements_synced': True,
            'doctor_exit_code': 1,
            'issues': ['changed:/repo/.idea/codeStyles/Project.xml'],
        },
        'local_setup': {
            'status': 'needs-bootstrap',
            'blocking_issue_count': 0,
            'advisory_issue_count': 1,
            'repair_commands': ['di-effect repo workspace completions'],
            'surfaces': [
                {
                    'surface_id': 'local-artifact-sinks',
                    'status': 'missing',
                    'blocking': False,
                    'advisory': True,
                    'issue_count': 1,
                }
            ],
        },
        'policy': {
            'read_only': True,
            'fail_closed_without_checks': True,
        },
    }


def _patch_sources(
    monkeypatch: pytest.MonkeyPatch,
    *,
    coordination_state: str = 'clear',
    python312_state: str = 'activation-required',
) -> None:
    monkeypatch.setattr(
        module,
        'build_autonomy_coordination_status',
        lambda **_kwargs: _coordination_payload(state=coordination_state),
    )
    monkeypatch.setattr(
        module,
        'build_python312_epoch_readiness',
        lambda *_args, **_kwargs: _python312_epoch_payload(state=python312_state),
    )

    def _readiness(*, rail: str = '', pack_id: str = '', slice_id: str = '') -> object:
        del pack_id
        if rail == 'capability':
            return _readiness_payload(
                rail='capability',
                slice_id='capability-pack-generalization',
            )
        return _readiness_payload(
            rail='governance',
            slice_id=slice_id or 'mutation-gate-promotion',
        )

    monkeypatch.setattr(module, 'transition_readiness_capsule_payload', _readiness)
    monkeypatch.setattr(
        module,
        'build_promotion_readiness_payload',
        lambda **_kwargs: _promotion_readiness_payload(),
    )


def _patch_landed_sources(
    monkeypatch: pytest.MonkeyPatch,
    *,
    python312_state: str = 'activation-required',
) -> None:
    _patch_sources(monkeypatch, python312_state=python312_state)

    def _readiness(*, rail: str = '', pack_id: str = '', slice_id: str = '') -> object:
        del pack_id
        if rail == 'capability':
            return _readiness_payload(
                rail='capability',
                slice_id='capability-pack-generalization',
                implementation_status='landed-current-lts-authoring-contract',
            )
        return _readiness_payload(
            rail='governance',
            slice_id=slice_id or 'mutation-gate-promotion',
            implementation_status='landed-current-lts-gated',
        )

    monkeypatch.setattr(module, 'transition_readiness_capsule_payload', _readiness)


# ============================================================================
# Tests
# ============================================================================


def test_execution_capsule_combines_coordination_readiness_epoch_and_promotion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_sources(monkeypatch)
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)

    payload = module.build_autonomy_execution_capsule(
        root=tmp_path,
        generated_at='2026-05-18T00:00:00Z',
    )

    assert payload['schema_version'] == 'di-effect.autonomy-execution-capsule.v1'
    assert payload['scope'] == 'agentic-global-execution-capsule'
    assert payload['coordination']['attention_state'] == 'clear'
    assert payload['coordination']['bounded_history_status'] == 'bounded'
    assert payload['coordination']['bounded_history_archive_refs'] == ['openspec/changes/archive']
    assert payload['readiness']['governance']['slice_id'] == 'mutation-gate-promotion'
    assert payload['readiness']['capability']['slice_id'] == 'capability-pack-generalization'
    assert 'extraction corpus' not in payload
    assert 'extraction_packs' not in payload
    assert payload['promotion_readiness']['status'] == 'blocked'
    assert payload['promotion_readiness']['effective_state'] == 'not-run'
    assert payload['promotion_readiness']['blocking_gate_count'] == 1
    assert payload['promotion_readiness']['latest_proof']['status'] == 'missing'
    assert payload['promotion_readiness']['host_env']['ready'] is True
    assert payload['promotion_readiness']['host_env']['non_blocking_issues'] == [
        'changed:/repo/.idea/codeStyles/Project.xml'
    ]
    assert payload['promotion_readiness']['local_setup']['status'] == 'needs-bootstrap'
    assert payload['promotion_readiness']['iteration_preflight']['strict_push_ready'] is False
    assert payload['promotion_readiness']['iteration_preflight']['readiness_state'] == 'not-run'
    assert payload['tao_convergence']['schema_version'] == 'di-effect.tao-convergence.v1'
    assert payload['tao_convergence']['subject_closure']['row_count'] == 3
    assert payload['tao_convergence']['gate_graph']['full_policy_left_shifted'] is True
    assert payload['python312_epoch']['state'] == 'activation-required'
    assert payload['python312_epoch']['root_default'] == '3.12'
    assert payload['python312_epoch']['packages_below_target_count'] == 0
    assert payload['next_action']['kind'] == 'implement-governance-readiness-slice'
    assert payload['next_action']['autocontinue_allowed'] is True
    assert payload['policy']['mutates_worktrees'] is False
    assert 'mutates_extraction_corpus' not in payload['policy']


def test_execution_capsule_blocks_autocontinue_on_coordination_attention(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_sources(monkeypatch, coordination_state='attention-required')
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)

    payload = module.build_autonomy_execution_capsule(root=tmp_path)

    assert payload['next_action']['kind'] == 'resolve-coordination-preflight'
    assert payload['next_action']['autocontinue_allowed'] is False
    assert payload['next_action']['requires_human'] is True


def test_execution_capsule_advances_from_landed_dual_rail_to_python312_epoch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_landed_sources(monkeypatch)
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)

    payload = module.build_autonomy_execution_capsule(root=tmp_path)

    assert payload['readiness']['governance']['implementation_status'] == (
        'landed-current-lts-gated'
    )
    assert payload['readiness']['capability']['implementation_status'] == (
        'landed-current-lts-authoring-contract'
    )
    assert payload['next_action']['kind'] == 'open-python312-epoch-transition'
    assert payload['next_action']['authority'] == 'python312-epoch-readiness'
    assert payload['next_action']['blocker_refs'] == ['root-default-python']


def test_execution_capsule_advances_after_epoch_active_to_target_topology(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_landed_sources(monkeypatch, python312_state='active')
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)

    payload = module.build_autonomy_execution_capsule(root=tmp_path)
    lines = module.autonomy_execution_capsule_summary_lines(payload)

    assert payload['python312_epoch']['state'] == 'active'
    assert payload['python312_epoch']['epoch_switch_status'] == 'completed'
    assert payload['post_lts_target_topology']['boundary_status'] == 'defined'
    assert payload['post_lts_target_topology']['activation_status'] == 'blocked'
    assert payload['post_lts_target_topology']['rust_hot_path_runtime_supported'] is False
    assert payload['post_lts_target_topology']['provider_execution_supported'] is False
    assert payload['post_lts_target_topology']['target_backend_execution_supported'] is False
    assert payload['next_action']['kind'] == 'close-post-lts-target-topology-prerequisites'
    assert payload['next_action']['authority'] == 'post-lts-target-topology-boundary'
    assert payload['next_action']['claims_target_backend_execution'] is False
    assert payload['next_action']['autocontinue_allowed'] is True
    assert payload['next_action']['requires_human'] is False
    assert payload['next_action']['claims_provider_execution'] is False
    assert payload['next_action']['claims_rust_hot_path_runtime'] is False
    assert (
        'python312_epoch: state=active root_default=3.12 package_below_target=0 blockers=0'
    ) in lines
    assert (
        'post_lts_target_topology: boundary=defined activation=blocked rust=false '
        'provider=false backend=false blockers=3'
    ) in lines
    assert (
        'tao_convergence: anchors=4 coordinates=4 subjects=3 gates=15 '
        'residual=refresh-promotion-proof'
    ) in lines
    assert (
        'deep_refs: coordination readiness capability python312 target-topology promotion-readiness'
    ) in lines
    assert (
        'next_action: define Rust hot-path boundary and adapter proof gates before target topology '
        'activation'
    ) in lines


def test_execution_capsule_reports_latest_promotion_readiness_proof(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_sources(monkeypatch)
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)
    monkeypatch.setattr(
        module,
        'build_promotion_readiness_proof_ref',
        lambda **_kwargs: {
            'schema_version': 'di-effect.autonomy-promotion-readiness-proof.v1',
            'proof_ref': 'var/artifacts/autonomy/promotion_readiness/latest.json',
            'status': 'passed',
            'fresh': True,
            'reason': 'fresh',
            'promotion_ready': True,
            'recorded_at': '2026-05-19T00:00:00Z',
            'evidence_refs': ['di-effect test changed'],
        },
    )

    payload = module.build_autonomy_execution_capsule(root=tmp_path)
    lines = module.autonomy_execution_capsule_summary_lines(payload)

    assert payload['promotion_readiness']['latest_proof']['status'] == 'passed'
    assert payload['promotion_readiness']['latest_proof']['promotion_ready'] is True
    assert payload['promotion_readiness']['effective_state'] == 'fresh-ready'
    assert payload['promotion_readiness']['promotion_ready'] is False
    assert payload['promotion_readiness']['effective_promotion_ready'] is True
    assert payload['promotion_readiness']['effective_blocking_gate_count'] == 0
    assert payload['promotion_readiness']['effective_blocking_gates'] == []
    assert payload['promotion_readiness']['iteration_preflight']['status'] == (
        'ready-with-fresh-proof'
    )
    assert payload['promotion_readiness']['iteration_preflight']['readiness_state'] == (
        'fresh-ready'
    )
    assert payload['promotion_readiness']['iteration_preflight']['strict_push_ready'] is True
    assert payload['promotion_readiness']['iteration_preflight']['fresh_proof_ready'] is True
    assert payload['promotion_readiness']['iteration_preflight']['unresolved_blocking_gates'] == []
    assert payload['promotion_readiness']['iteration_preflight']['next_action'] == (
        "DI_EFFECT_HOOKS='push=strict/branch' git push origin dev"
    )
    assert payload['deep_context_refs']['promotion_readiness_proof_ref'] == (
        'var/artifacts/autonomy/promotion_readiness/latest.json'
    )
    assert (
        payload['deep_context_refs']['tao_convergence_ref'] == 'execution_capsule.tao_convergence'
    )
    assert (
        'promotion_readiness: effective=fresh-ready payload=blocked proof=passed unresolved=0'
        in (lines)
    )
    assert 'promotion_effective: ready=true blockers=0' in lines
    assert (
        'iteration_preflight: state=fresh-ready status=ready-with-fresh-proof '
        'strict_push_ready=true host_env=true issues=1'
    ) in lines


def test_execution_capsule_keeps_stale_promotion_proof_blocked(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_sources(monkeypatch)
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)
    monkeypatch.setattr(
        module,
        'build_promotion_readiness_proof_ref',
        lambda **_kwargs: {
            'schema_version': 'di-effect.autonomy-promotion-readiness-proof.v1',
            'proof_ref': 'var/artifacts/autonomy/promotion_readiness/latest.json',
            'status': 'stale',
            'fresh': False,
            'reason': 'head-mismatch',
            'promotion_ready': False,
            'recorded_at': '2026-05-19T00:00:00Z',
            'evidence_refs': ['di-effect test changed'],
        },
    )

    payload = module.build_autonomy_execution_capsule(root=tmp_path)
    preflight = payload['promotion_readiness']['iteration_preflight']

    assert preflight['status'] == 'blocked'
    assert preflight['readiness_state'] == 'stale-proof'
    assert preflight['strict_push_ready'] is False
    assert preflight['fresh_proof_ready'] is False
    assert preflight['proof_status'] == 'stale'
    assert preflight['proof_reason'] == 'head-mismatch'
    assert preflight['next_action'] == (
        'di-effect repo autonomy promotion-readiness --run-checks --record-proof --strict'
    )


def test_execution_capsule_reports_fresh_blocked_promotion_proof(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_sources(monkeypatch)
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)
    monkeypatch.setattr(
        module,
        'build_promotion_readiness_proof_ref',
        lambda **_kwargs: {
            'schema_version': 'di-effect.autonomy-promotion-readiness-proof.v1',
            'proof_ref': 'var/artifacts/autonomy/promotion_readiness/latest.json',
            'status': 'failed',
            'fresh': True,
            'reason': 'fresh',
            'promotion_ready': False,
            'recorded_at': '2026-05-19T00:00:00Z',
            'evidence_refs': ['di-effect policy run --mode full'],
        },
    )

    payload = module.build_autonomy_execution_capsule(root=tmp_path)
    preflight = payload['promotion_readiness']['iteration_preflight']

    assert payload['promotion_readiness']['effective_state'] == 'fresh-blocked'
    assert preflight['readiness_state'] == 'fresh-blocked'
    assert preflight['strict_push_ready'] is False


def test_execution_capsule_cli_emits_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: object,
) -> None:
    _patch_sources(monkeypatch)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)

    exit_code = module.main(['--output', 'json'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['schema_version'] == 'di-effect.autonomy-execution-capsule.v1'
    assert payload['next_action']['selected_slice_id'] == 'mutation-gate-promotion'


def test_execution_capsule_command_plane_registration_is_importable() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.autonomy.execution-capsule')

    assert spec is not None
    assert spec.path == ('repo', 'autonomy', 'execution-capsule')
    assert spec.kind == 'callable'
    assert spec.module == 'di_effect_tooling.repo.autonomy.execution_capsule'


def test_python312_epoch_command_plane_registration_is_importable() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.epoch.python312-readiness')

    assert spec is not None
    assert spec.path == ('repo', 'epoch', 'python312-readiness')
    assert spec.kind == 'callable'
    assert spec.module == 'di_effect_governance.epoch.python312_cli'

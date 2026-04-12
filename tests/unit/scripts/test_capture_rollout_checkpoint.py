"""Tests for scripts.ops.capture_rollout_checkpoint."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.ops import capture_rollout_checkpoint as module
from tests._json import load_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_run_writes_checkpoint_and_handoff(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_head_branch', lambda _root: 'task/test')  # noqa: ARG005
    monkeypatch.setattr(module, '_utc_id', lambda: '20260308T120000Z')
    monkeypatch.setattr(module, '_utc_iso', lambda: '2026-03-08T12:00:00Z')
    args = SimpleNamespace(
        stage='provider_readiness',
        next_action='Implement provider boundary',
        status='green',
        checkpoint_id='',
        owner='owner-a',
        branch='',
        in_progress=['item-1'],
        blocked=['item-2'],
        work_item=['item-1', 'item-2'],
        spec_ref=['openspec/specs/provider-boundaries/spec.md'],
        evidence_ref=['var/evidence/test.log'],
        recovery_command=['python -m scripts.run.run_policy --mode fast --changed-only'],
        handoff_last_step='Published doc-first baseline',
        handoff_rollback_hint='Revert previous commit if provider bootstrap fails.',
        write_handoff=True,
        output_root='var/evidence/rollout',
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 0

    checkpoint_path = (
        tmp_path
        / 'var'
        / 'evidence'
        / 'rollout'
        / 'checkpoints'
        / '20260308T120000Z-provider-readiness.json'
    )
    assert checkpoint_path.exists()
    payload = load_json_mapping_file(checkpoint_path)
    assert payload['metadata']['branch'] == 'task/test'
    assert payload['work_ledger']['next_action'] == 'Implement provider boundary'
    assert payload['work_ledger']['recovery_commands'] == [
        'python -m scripts.run.run_policy --mode fast --changed-only'
    ]
    assert payload['spec_ledger']['touched_refs'] == ['openspec/specs/provider-boundaries/spec.md']
    assert payload['transition_capsule']['subject_kind'] == 'stage'
    assert payload['transition_capsule']['subject_id'] == 'provider_readiness'
    assert payload['transition_capsule']['actor_id'] == 'owner-a'
    assert payload['transition_capsule']['recovery_commands'] == [
        'python -m scripts.run.run_policy --mode fast --changed-only'
    ]

    handoff_path = (
        tmp_path
        / 'var'
        / 'evidence'
        / 'rollout'
        / 'handoffs'
        / '20260308T120000Z-provider-readiness.md'
    )
    assert handoff_path.exists()
    handoff_text = handoff_path.read_text(encoding='utf-8')
    assert 'Recovery Start Step' in handoff_text
    assert 'Implement provider boundary' in handoff_text
    assert 'Evidence References' in handoff_text
    assert 'var/evidence/test.log' in handoff_text
    assert 'Recommended Commands' in handoff_text
    assert 'python -m scripts.run.run_policy --mode fast --changed-only' in handoff_text


def test_run_rejects_invalid_status():
    args = SimpleNamespace(
        stage='provider_readiness',
        next_action='x',
        status='unknown',
        checkpoint_id='',
        owner='',
        branch='',
        in_progress=[],
        blocked=[],
        work_item=[],
        spec_ref=[],
        evidence_ref=[],
        recovery_command=[],
        handoff_last_step='',
        handoff_rollback_hint='',
        write_handoff=False,
        output_root='var/evidence/rollout',
    )
    with pytest.raises(typer.BadParameter, match='status must be one of'):
        module._run(args)  # noqa: SLF001


def test_default_checkpoint_id_normalizes_stage_tokens(monkeypatch):
    monkeypatch.setattr(module, '_utc_id', lambda: '20260308T120000Z')
    checkpoint_id = module._default_checkpoint_id('Runtime Enforcement')  # noqa: SLF001
    assert checkpoint_id == '20260308T120000Z-runtime-enforcement'


def test_render_handoff_red_without_blockers_includes_todo_marker():
    payload = {
        'checkpoint_id': 'ck-01',
        'metadata': {
            'timestamp': '2026-03-08T12:00:00Z',
            'owner': 'owner-a',
            'branch': 'dev',
            'stage': 'docs_governance',
            'status': 'red',
        },
        'work_ledger': {
            'work_items': [],
            'in_progress': [],
            'blocked': [],
            'next_action': 'fix docs_governance',
            'recovery_commands': [],
        },
        'spec_ledger': {'touched_refs': []},
        'validation_ledger': {'evidence_refs': []},
    }
    args = SimpleNamespace(
        handoff_last_step='failed',
        handoff_rollback_hint='rollback',
    )
    rendered = module._render_handoff(payload, args)  # noqa: SLF001
    assert 'TODO: fill blocker detail for red status.' in rendered


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'capture_rollout_checkpoint.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'status = "yellow"',
                'write_handoff = false',
                'output_root = "var/evidence/custom-rollout"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_CAPTURE_ROLLOUT_CHECKPOINT_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.status == 'yellow'  # noqa: SLF001
        assert reloaded._DEFAULTS.write_handoff is False  # noqa: SLF001
        assert reloaded._DEFAULTS.output_root == 'var/evidence/custom-rollout'  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_CAPTURE_ROLLOUT_CHECKPOINT_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)

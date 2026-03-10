"""Tests for scripts.ops.capture_rollout_checkpoint."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.ops import capture_rollout_checkpoint as module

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
        spec_ref=['specs/active/0007-enterprise-agentic-collaboration-platform.md'],
        evidence_ref=['var/evidence/test.log'],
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
    payload = json.loads(checkpoint_path.read_text(encoding='utf-8'))
    assert payload['metadata']['branch'] == 'task/test'
    assert payload['work_ledger']['next_action'] == 'Implement provider boundary'
    assert payload['spec_ledger']['touched_refs'] == [
        'specs/active/0007-enterprise-agentic-collaboration-platform.md'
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

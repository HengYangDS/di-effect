"""Tests for control-plane task convergence projections."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_cli.control_plane.commands.tasking.status as status_module
import di_effect_cli.control_plane.state.analysis.awareness._task_reports as _task_reports
import di_effect_cli.control_plane.state.analysis.task.completion_claims as claims_module
import di_effect_cli.control_plane.state.analysis.task.convergence as convergence_module
from di_effect_cli.control_plane.state.analysis.task.convergence import (
    resolve_task_convergence_profile_sources,
)
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _task_with_capsule(
    capsule: dict[str, object],
    *,
    task_id: str = 'task-1',
) -> dict[str, object]:
    return {
        'id': task_id,
        'status': 'now',
        'task_branch': f'task/{task_id}',
        'handoff_json_ref': f'control_plane/handoffs/{task_id}.json',
        'transition_capsule': {
            'subject_kind': 'task',
            'subject_id': task_id,
            'execution_disposition': 'handoff',
            **capsule,
        },
    }


def _ready_closeout_plan() -> dict[str, object]:
    return {
        'closeout_ready': True,
        'handoff_ready': True,
        'proof_commands': [
            'pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py'
        ],
        'rollback_boundary': 'branch:task/task-1',
    }


def _write_task_chronicle(
    root: Path,
    *,
    task_id: str = 'task-1',
    task_branch: str = 'task/task-1',
    event_id: str = 'event-task-1',
) -> None:
    chronicle = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle.parent.mkdir(parents=True, exist_ok=True)
    chronicle.write_text(
        json.dumps(
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.handoff',
                'recorded_at_utc': '2099-01-02T03:04:05Z',
                'event_id': event_id,
                'task_id': task_id,
                'task_branch': task_branch,
                'payload': {
                    'type': 'task.handoff',
                    'task_id': task_id,
                    'task_branch': task_branch,
                    'event_id': event_id,
                },
            }
        )
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_convergence_profile_reports_ready_local_completion_claim(tmp_path: Path) -> None:
    _write_task_chronicle(tmp_path)
    task = _task_with_capsule(
        {
            'next_action': 'run targeted proof',
            'spec_refs': ['openspec/changes/typed-completion-claims/proposal.md'],
            'recovery_commands': ['pytest tests/unit/di_effect_cli/test_control_plane_task.py'],
            'owner_surface': 'packages/di-effect-cli/**',
            'proof_closure': 'tests.unit.di_effect_cli.test_control_plane_task_convergence',
            'integration_destination': 'dev',
            'projection_policy': 'source-before-projection',
            'rollback_boundary': 'branch:task/task-1',
            'file_manifest': [
                'packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/convergence.py'
            ],
            'proof_commands': [
                'pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py'
            ],
            'closeout_commands': ['di-effect repo task-branch closeout task/task-1'],
        }
    )

    profile = resolve_task_convergence_profile_sources(
        task,
        task_id='task-1',
        tasks={'task-1': task},
        root=tmp_path,
    )

    claims = profile['completion_claims']
    local_claim = claims['local_task_complete']
    assert local_claim['ready'] is True
    assert local_claim['proof_refs'] == [
        'pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py'
    ]
    assert local_claim['chronicle_refs'] == ['var/system/chronicle.jsonl#event_id=event-task-1']
    assert local_claim['evidence_refs'] == ['var/system/chronicle.jsonl#event_id=event-task-1']
    assert local_claim['blocking_gaps'] == []
    assert local_claim['stronger_claims_not_satisfied'] == ['publication_complete']


def test_convergence_profile_blocks_local_completion_on_closeout_gaps() -> None:
    task = _task_with_capsule(
        {
            'next_action': 'resume focused implementation',
            'spec_refs': ['openspec/changes/typed-completion-claims/proposal.md'],
        }
    )

    profile = resolve_task_convergence_profile_sources(
        task,
        task_id='task-1',
        tasks={'task-1': task},
    )

    local_claim = profile['completion_claims']['local_task_complete']
    assert local_claim['ready'] is False
    assert 'owner_surface' in local_claim['blocking_gaps']
    assert 'proof_closure' in local_claim['blocking_gaps']
    assert 'file_manifest' in local_claim['blocking_gaps']
    assert local_claim['stronger_claims_not_satisfied'] == []


def test_convergence_profile_keeps_publication_completion_conservative() -> None:
    task = _task_with_capsule(
        {
            'next_action': 'run targeted proof',
            'spec_refs': ['openspec/changes/typed-completion-claims/proposal.md'],
            'recovery_commands': ['pytest tests/unit/di_effect_cli/test_control_plane_task.py'],
            'owner_surface': 'packages/di-effect-cli/**',
            'proof_closure': 'tests.unit.di_effect_cli.test_control_plane_task_convergence',
            'integration_destination': 'dev',
            'projection_policy': 'source-before-projection',
            'rollback_boundary': 'branch:task/task-1',
            'file_manifest': [
                'packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/convergence.py'
            ],
            'proof_commands': [
                'pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py'
            ],
            'closeout_commands': ['di-effect repo task-branch closeout task/task-1'],
        }
    )

    profile = resolve_task_convergence_profile_sources(
        task,
        task_id='task-1',
        tasks={'task-1': task},
    )

    publication_claim = profile['completion_claims']['publication_complete']
    assert publication_claim == {
        'claim_type': 'publication_complete',
        'ready': False,
        'proof_refs': [],
        'chronicle_refs': [],
        'evidence_refs': [],
        'blocking_gaps': ['publication_proof', 'chronicle_evidence'],
        'stronger_claims_not_satisfied': [],
    }


def test_convergence_profiles_reuse_completion_claim_context(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls: list[Path | None] = []

    def resolve_context(root: Path | None) -> dict[str, object]:
        calls.append(root)
        return {'root': None}

    monkeypatch.setattr(convergence_module, 'resolve_completion_claim_context', resolve_context)
    task_1 = _task_with_capsule(
        {
            'next_action': 'run first proof',
            'spec_refs': ['openspec/changes/typed-completion-claims/proposal.md'],
        }
    )
    task_2 = _task_with_capsule(
        {
            'next_action': 'run second proof',
            'spec_refs': ['openspec/changes/typed-completion-claims/proposal.md'],
        },
        task_id='task-2',
    )

    profiles = convergence_module.resolve_task_convergence_profiles_sources(
        tasks={'task-1': task_1, 'task-2': task_2},
        root=tmp_path,
    )

    assert sorted(profiles) == ['task-1', 'task-2']
    assert calls == [tmp_path]


def test_status_task_payload_exposes_completion_claims(tmp_path: Path) -> None:
    _write_task_chronicle(tmp_path)
    task = _task_with_capsule(
        {
            'next_action': 'run targeted proof',
            'spec_refs': ['openspec/changes/status-completion-claims/proposal.md'],
            'recovery_commands': ['pytest tests/unit/di_effect_cli/test_control_plane_task.py'],
            'owner_surface': 'packages/di-effect-cli/**',
            'proof_closure': 'tests.unit.di_effect_cli.test_control_plane_task_convergence',
            'integration_destination': 'dev',
            'projection_policy': 'source-before-projection',
            'rollback_boundary': 'branch:task/task-1',
            'file_manifest': [
                'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/tasking/status.py'
            ],
            'proof_commands': [
                'pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py'
            ],
            'closeout_commands': ['di-effect repo task-branch closeout task/task-1'],
        }
    )

    payload = status_module._status_task_payload(  # noqa: SLF001
        task,
        None,
        None,
        None,
        None,
        root=tmp_path,
        handoffs_dir=tmp_path / 'handoffs',
    )

    assert payload['completion_claims']['local_task_complete']['ready'] is True
    assert payload['completion_claims']['local_task_complete']['chronicle_refs'] == [
        'var/system/chronicle.jsonl#event_id=event-task-1'
    ]
    assert payload['completion_claims']['publication_complete']['ready'] is False
    assert payload['completion_claims']['local_task_complete']['stronger_claims_not_satisfied'] == [
        'publication_complete'
    ]


def test_completion_claims_report_ready_publication_when_public_refs_are_proven(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_task_chronicle(tmp_path)
    monkeypatch.setattr(claims_module, '_repo_is_git_checkout', lambda _root: True)
    monkeypatch.setattr(claims_module, '_git_worktree_dirty', lambda _root: False)
    monkeypatch.setattr(claims_module, 'git_ref_exists', lambda _root, _ref: True)
    monkeypatch.setattr(
        claims_module,
        '_git_is_ancestor',
        lambda _root, *, older, newer: (
            older == 'task/task-1' and newer in {'origin/dev', 'origin/master'}
        ),
    )
    monkeypatch.setattr(
        claims_module,
        '_current_public_ref_shas',
        lambda _root: {
            'dev': '0644a556d3561f28600e96e54cc468c29d979218',
            'master': '0644a556d3561f28600e96e54cc468c29d979218',
        },
    )
    monkeypatch.setattr(claims_module, '_remote_ci_public_ref_success_gap', lambda *_a, **_k: '')

    claims = claims_module.completion_claims_from_closeout_plan(
        _ready_closeout_plan(),
        root=tmp_path,
        task_branch='task/task-1',
    )

    publication_claim = claims['publication_complete']
    assert publication_claim['ready'] is True
    assert publication_claim['blocking_gaps'] == []
    assert 'origin/dev@0644a556d356' in publication_claim['proof_refs']
    assert 'origin/master@0644a556d356' in publication_claim['proof_refs']
    assert 'var/evidence/ci/remote-pipelines.events.jsonl' in publication_claim['proof_refs']
    assert publication_claim['chronicle_refs'] == [
        'var/system/chronicle.jsonl#event_id=event-task-1'
    ]
    assert 'var/evidence/ci/remote-pipelines.events.jsonl' in publication_claim['evidence_refs']
    assert 'var/system/chronicle.jsonl#event_id=event-task-1' in publication_claim['evidence_refs']
    assert claims['local_task_complete']['stronger_claims_not_satisfied'] == []


def test_completion_claims_block_local_completion_without_chronicle_evidence(
    tmp_path: Path,
) -> None:
    claims = claims_module.completion_claims_from_closeout_plan(
        _ready_closeout_plan(),
        root=tmp_path,
        task_branch='task/task-1',
    )

    local_claim = claims['local_task_complete']
    assert local_claim['ready'] is False
    assert local_claim['chronicle_refs'] == []
    assert local_claim['evidence_refs'] == []
    assert local_claim['blocking_gaps'] == ['chronicle_evidence']
    assert local_claim['stronger_claims_not_satisfied'] == []


def test_completion_claims_block_publication_when_task_branch_is_not_public(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_task_chronicle(tmp_path)
    monkeypatch.setattr(claims_module, '_repo_is_git_checkout', lambda _root: True)
    monkeypatch.setattr(claims_module, '_git_worktree_dirty', lambda _root: False)
    monkeypatch.setattr(claims_module, 'git_ref_exists', lambda _root, _ref: True)
    monkeypatch.setattr(claims_module, '_git_is_ancestor', lambda *_a, **_k: False)
    monkeypatch.setattr(
        claims_module,
        '_current_public_ref_shas',
        lambda _root: {
            'dev': '0644a556d3561f28600e96e54cc468c29d979218',
            'master': '0644a556d3561f28600e96e54cc468c29d979218',
        },
    )
    monkeypatch.setattr(claims_module, '_remote_ci_public_ref_success_gap', lambda *_a, **_k: '')

    claims = claims_module.completion_claims_from_closeout_plan(
        _ready_closeout_plan(),
        root=tmp_path,
        task_branch='task/task-1',
    )

    publication_claim = claims['publication_complete']
    assert publication_claim['ready'] is False
    assert publication_claim['blocking_gaps'] == [
        'dev_contains_task_branch',
        'master_contains_task_branch',
    ]
    assert claims['local_task_complete']['stronger_claims_not_satisfied'] == [
        'publication_complete'
    ]


def test_completion_claims_require_local_task_branch_role(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_task_chronicle(tmp_path)
    monkeypatch.setattr(claims_module, '_repo_is_git_checkout', lambda _root: True)
    monkeypatch.setattr(claims_module, '_git_worktree_dirty', lambda _root: False)
    monkeypatch.setattr(claims_module, 'git_ref_exists', lambda _root, _ref: True)
    monkeypatch.setattr(claims_module, '_git_is_ancestor', lambda *_a, **_k: True)
    monkeypatch.setattr(
        claims_module,
        '_current_public_ref_shas',
        lambda _root: {
            'dev': '0644a556d3561f28600e96e54cc468c29d979218',
            'master': '0644a556d3561f28600e96e54cc468c29d979218',
        },
    )
    monkeypatch.setattr(claims_module, '_remote_ci_public_ref_success_gap', lambda *_a, **_k: '')

    claims = claims_module.completion_claims_from_closeout_plan(
        _ready_closeout_plan(),
        root=tmp_path,
        task_branch='origin/dev',
    )

    publication_claim = claims['publication_complete']
    assert publication_claim['ready'] is False
    assert publication_claim['blocking_gaps'] == ['task_branch_role']


def test_completion_claims_treat_unknown_git_dirty_state_as_blocking(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_task_chronicle(tmp_path)
    monkeypatch.setattr(claims_module, '_repo_is_git_checkout', lambda _root: True)
    monkeypatch.setattr(claims_module, 'git_is_dirty', lambda _root: None)
    monkeypatch.setattr(claims_module, 'git_ref_exists', lambda _root, _ref: True)
    monkeypatch.setattr(claims_module, '_git_is_ancestor', lambda *_a, **_k: True)
    monkeypatch.setattr(
        claims_module,
        '_current_public_ref_shas',
        lambda _root: {
            'dev': '0644a556d3561f28600e96e54cc468c29d979218',
            'master': '0644a556d3561f28600e96e54cc468c29d979218',
        },
    )
    monkeypatch.setattr(claims_module, '_remote_ci_public_ref_success_gap', lambda *_a, **_k: '')

    claims = claims_module.completion_claims_from_closeout_plan(
        _ready_closeout_plan(),
        root=tmp_path,
        task_branch='task/task-1',
    )

    assert claims['publication_complete']['ready'] is False
    assert 'workspace_clean' in claims['publication_complete']['blocking_gaps']


def test_awareness_task_report_exposes_completion_claims(tmp_path: Path) -> None:
    _write_task_chronicle(tmp_path)
    task = _task_with_capsule(
        {
            'next_action': 'run targeted proof',
            'spec_refs': ['openspec/changes/awareness-completion-claims/proposal.md'],
            'recovery_commands': ['pytest tests/unit/di_effect_cli/test_control_plane_task.py'],
            'owner_surface': 'packages/di-effect-cli/**',
            'proof_closure': 'tests.unit.di_effect_cli.test_control_plane_task_convergence',
            'integration_destination': 'dev',
            'projection_policy': 'source-before-projection',
            'rollback_boundary': 'branch:task/task-1',
            'file_manifest': [
                'packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/awareness/_task_reports.py'
            ],
            'proof_commands': [
                'pytest tests/unit/di_effect_cli/test_control_plane_task_convergence.py'
            ],
            'closeout_commands': ['di-effect repo task-branch closeout task/task-1'],
        }
    )

    reports = _task_reports._build_task_reports(  # noqa: SLF001
        {'task-1': task},
        {},
        {},
        [],
        [],
        paths=TestNamespace(root=tmp_path, handoffs_dir=tmp_path / 'handoffs'),
        task_executions={},
    )

    claims = reports['task-1']['completion_claims']
    assert claims['local_task_complete']['ready'] is True
    assert claims['local_task_complete']['chronicle_refs'] == [
        'var/system/chronicle.jsonl#event_id=event-task-1'
    ]
    assert claims['publication_complete']['ready'] is False
    assert claims['publication_complete']['blocking_gaps'] == ['publication_proof']

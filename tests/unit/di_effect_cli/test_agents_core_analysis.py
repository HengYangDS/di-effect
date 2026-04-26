"""Tests for di_effect_cli.agents analysis helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.core.time as time_mod
import di_effect_cli.agents.state.analysis.convergence as convergence_mod
import di_effect_cli.agents.state.analysis.coordination as coordination_mod
import di_effect_cli.agents.state.analysis.execution_mode as execution_mode_mod
import di_effect_cli.agents.state.analysis.score as score_mod
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_score_analyze_and_select():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'UNDEFINED',
            'status': 'now',
            'files': ['a.py'],
            'priority': 1,
            'updated': time_mod.now_ts(),
            'reason': '',
        },
        't2': {
            'id': 't2',
            'title': 'Task 2',
            'status': 'blocked',
            'files': ['a.py', 'b.py'],
            'priority': 0,
            'updated': time_mod.now_ts(),
            'reason': '',
        },
    }
    leases = {
        't2': {'task_id': 't2', 'agent': 'agent-2', 'stale': True},
        'ghost': {'task_id': 'ghost', 'agent': 'agent-3', 'stale': False},
    }
    analysis = score_mod.analyze_state(tasks, leases)
    assert analysis['warnings']
    assert analysis['suggestions']

    score_config = {
        'status_weight': {'now': 10, 'next': 5, 'blocked': 1},
        'priority_weight': 2,
        'unleased_bonus': 1,
        'now_without_lease_bonus': 2,
        'stale_lease_bonus': 3,
        'overlap_penalty': 1,
        'missing_title_penalty': 1,
        'missing_files_penalty': 1,
        'blocked_missing_reason_penalty': 1,
        'age_minutes_weight': 0.1,
        'max_age_bonus': 5,
    }
    candidate = score_mod.select_candidate(tasks, leases, True, True, score_config)
    assert candidate
    assert candidate['task_id'] in {'t1', 't2'}


def test_select_candidate_prefers_start_ready_task_over_higher_scored_start_gap():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'Task 1',
            'status': 'next',
            'task_branch': 'task/t1',
            'files': ['packages/t1.py'],
            'priority': 10,
            'updated': time_mod.now_ts(),
        },
        't2': {
            'id': 't2',
            'title': 'Task 2',
            'status': 'next',
            'task_branch': 'task/t2',
            'files': ['packages/t2.py'],
            'priority': 0,
            'updated': time_mod.now_ts(),
            'transitions': [
                {
                    'owner_surfaces': ['packages/demo/**'],
                    'proof_set_ids': ['tests.unit.demo'],
                }
            ],
        },
    }

    candidate = score_mod.select_candidate(
        tasks,
        leases={},
        include_stale=False,
        avoid_overlap=False,
        score_config={
            'status_weight': {'next': 1},
            'unleased_bonus': 1,
            'priority_weight': 10,
        },
    )

    assert candidate
    assert candidate['task_id'] == 't2'
    assert candidate['start_ready'] is True
    assert candidate['start_gap_fields'] == []


def test_select_candidate_prefers_owner_wip_ready_task_over_higher_scored_blocked_owner():
    tasks = {
        't-live': {
            'id': 't-live',
            'title': 'Live owner slice',
            'status': 'next',
            'task_branch': 'task/t-live',
            'files': ['packages/demo/live.py'],
            'updated': time_mod.now_ts(),
            'transitions': [
                {
                    'owner_surfaces': ['packages/demo/**'],
                    'proof_set_ids': ['tests.unit.demo.live'],
                }
            ],
        },
        't-blocked': {
            'id': 't-blocked',
            'title': 'Blocked by owner WIP',
            'status': 'next',
            'task_branch': 'task/t-blocked',
            'files': ['packages/demo/next.py'],
            'priority': 10,
            'updated': time_mod.now_ts(),
            'transitions': [
                {
                    'owner_surfaces': ['packages/demo/**'],
                    'proof_set_ids': ['tests.unit.demo.next'],
                }
            ],
        },
        't-free': {
            'id': 't-free',
            'title': 'Independent owner slice',
            'status': 'next',
            'task_branch': 'task/t-free',
            'files': ['packages/other/task.py'],
            'priority': 0,
            'updated': time_mod.now_ts(),
            'transitions': [
                {
                    'owner_surfaces': ['packages/other/**'],
                    'proof_set_ids': ['tests.unit.other.task'],
                }
            ],
        },
    }

    candidate = score_mod.select_candidate(
        tasks,
        leases={},
        include_stale=False,
        avoid_overlap=False,
        score_config={
            'status_weight': {'next': 1},
            'unleased_bonus': 1,
            'priority_weight': 10,
        },
        task_executions={
            't-live': {
                'task_id': 't-live',
                'disposition': 'handoff',
            }
        },
    )

    assert candidate
    assert candidate['task_id'] == 't-free'
    assert candidate['owner_wip_ready'] is True


def test_coordination_state_tracks_shared_owner_and_blocked_overlap():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'Task 1',
            'status': 'now',
            'files': ['shared.py', 'private.py'],
            'shared_files': ['shared.py'],
            'shared_file_owner_task_id': 't1',
        },
        't2': {
            'id': 't2',
            'title': 'Task 2',
            'status': 'next',
            'files': ['shared.py', 'conflict.py'],
            'shared_files': ['shared.py'],
            'shared_file_owner_task_id': 't1',
        },
        't3': {
            'id': 't3',
            'title': 'Task 3',
            'status': 'next',
            'files': ['conflict.py'],
            'shared_files': [],
            'shared_file_owner_task_id': '',
        },
    }
    leases = {
        't1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False},
        't2': {'task_id': 't2', 'agent': 'agent-2', 'stale': False},
    }
    coordination = coordination_mod.build_coordination_state(tasks, leases)
    assert coordination['files']['shared.py']['status'] == 'shared-owned'
    assert coordination['files']['shared.py']['owner_task_id'] == 't1'
    assert 'shared.py' in coordination['tasks']['t1']['owned_shared_files']
    assert 'shared.py' in coordination['tasks']['t2']['non_owned_shared_files']
    assert coordination['files']['conflict.py']['status'] == 'blocked'
    assert 'conflict.py' in coordination['tasks']['t2']['blocked_overlap_files']


def test_execution_mode_reports_split_authority(monkeypatch):
    monkeypatch.setattr(
        execution_mode_mod,
        'resolve_control_plane_lock_status',
        lambda *args, **kwargs: {
            'provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'control_plane_locked': True,
            'ready': False,
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
        },
    )

    payload = execution_mode_mod.build_execution_mode(local_task_count=3)

    assert payload['mode'] == 'local-first-split-authority'
    assert payload['mutation_plane'] == 'control_plane'
    assert payload['authority_plane'] == 'youtrack'
    assert payload['direct_provider_mutations'] is False
    assert payload['runtime_task_count'] == 3
    assert payload['local_only_operations']
    assert 'the local agents runtime rooted at' in payload['summary']
    assert any('the local agents runtime rooted at' in warning for warning in payload['warnings'])
    assert any('DI_EFFECT_YOUTRACK_TOKEN' in warning for warning in payload['warnings'])


def test_execution_mode_reports_aligned_local_authority(monkeypatch):
    monkeypatch.setattr(
        execution_mode_mod,
        'resolve_control_plane_lock_status',
        lambda *args, **kwargs: {
            'provider': 'control_plane',
            'single_master_provider': 'control_plane',
            'control_plane_locked': True,
            'ready': True,
            'missing_env': [],
        },
    )

    payload = execution_mode_mod.build_execution_mode(local_task_count=1)

    assert payload['mode'] == 'aligned-local-authority'
    assert payload['authority_plane'] == 'control_plane'
    assert payload['direct_provider_mutations'] is True
    assert payload['provider_projection_active'] is True
    assert payload['local_only_operations'] == []
    assert 'the local agents runtime rooted at' in payload['summary']
    assert payload['warnings'] == []


def test_execution_mode_reports_runtime_root_from_override(monkeypatch, tmp_path: Path) -> None:
    checkout_root = tmp_path / 'checkout'
    shared_agents_dir = tmp_path / 'shared-agents'
    monkeypatch.setattr(
        execution_mode_mod,
        'resolve_control_plane_lock_status',
        lambda *args, **kwargs: {
            'provider': 'control_plane',
            'single_master_provider': 'control_plane',
            'control_plane_locked': True,
            'ready': True,
            'missing_env': [],
        },
    )
    monkeypatch.setattr(
        execution_mode_mod,
        'get_paths',
        lambda: SimpleNamespace(root=checkout_root, base_dir=shared_agents_dir),
    )

    payload = execution_mode_mod.build_execution_mode(local_task_count=1)

    assert payload['runtime_state_root'] == shared_agents_dir.as_posix()
    assert shared_agents_dir.as_posix() in payload['summary']


def test_convergence_snapshot_suppresses_legacy_changed_manifest_when_governance_is_bound(
    monkeypatch,
    tmp_path: Path,
) -> None:
    governance_manifest = tmp_path / 'var' / 'tmp' / 'governance.json'
    changed_manifest = tmp_path / 'var' / 'tmp' / 'changed.txt'
    governance_manifest.parent.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        governance_manifest,
        {
            'schema_version': 1,
            'paths': ['packages/demo.py'],
        },
        indent=2,
        sort_keys=True,
    )
    changed_manifest.write_text('packages/demo.py\n', encoding='utf-8')
    monkeypatch.setattr(
        convergence_mod,
        '_current_checkout_payload',
        lambda _paths: {
            'checkout_root': tmp_path.as_posix(),
            'checkout_branch': 'task/demo',
            'checkout_kind': 'linked',
            'primary_root': tmp_path.as_posix(),
            'primary_expected_branch': 'dev',
        },
    )

    snapshot = convergence_mod.build_convergence_snapshot(
        paths=SimpleNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            state_root=tmp_path,
            base_dir=tmp_path / 'var' / 'agents',
        ),
        heartbeats=[],
        env={
            'DI_EFFECT_CHANGED_FILES_MANIFEST': changed_manifest.as_posix(),
            'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST': governance_manifest.as_posix(),
        },
    )

    assert snapshot['changed_scope']['authority'] == 'governance_facts'
    assert snapshot['changed_scope']['source'] == 'governance_facts_manifest'
    assert 'changed_files_manifest' not in snapshot['changed_scope']
    assert snapshot['changed_scope']['governance_facts_manifest']['path'] == (
        governance_manifest.resolve().as_posix()
    )
    assert any(
        'Legacy changed-files manifest binding is ignored' in warning
        for warning in snapshot['changed_scope']['warnings']
    )


def test_convergence_snapshot_reports_legacy_transport_without_public_manifest_projection(
    monkeypatch,
    tmp_path: Path,
) -> None:
    changed_manifest = tmp_path / 'var' / 'tmp' / 'changed.txt'
    changed_manifest.parent.mkdir(parents=True, exist_ok=True)
    changed_manifest.write_text('packages/demo.py\n', encoding='utf-8')
    monkeypatch.setattr(
        convergence_mod,
        '_current_checkout_payload',
        lambda _paths: {
            'checkout_root': tmp_path.as_posix(),
            'checkout_branch': 'task/demo',
            'checkout_kind': 'linked',
            'primary_root': tmp_path.as_posix(),
            'primary_expected_branch': 'dev',
        },
    )

    snapshot = convergence_mod.build_convergence_snapshot(
        paths=SimpleNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            state_root=tmp_path,
            base_dir=tmp_path / 'var' / 'agents',
        ),
        heartbeats=[],
        env={
            'DI_EFFECT_CHANGED_FILES_MANIFEST': changed_manifest.as_posix(),
        },
    )

    assert snapshot['changed_scope']['authority'] == ''
    assert snapshot['changed_scope']['source'] == 'legacy_transport'
    assert 'changed_files_manifest' not in snapshot['changed_scope']


def test_convergence_snapshot_projects_activation_obligations_from_governance_facts(
    monkeypatch,
    tmp_path: Path,
) -> None:
    governance_manifest = tmp_path / 'var' / 'tmp' / 'governance.json'
    governance_manifest.parent.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        governance_manifest,
        {
            'schema_version': 1,
            'paths': ['packages/demo.py'],
            'activation': {
                'paths': ['packages/demo.py'],
                'skills': [
                    {
                        'name': 'kernel-convergence',
                        'pre_reads': ['rules/agents/agents.md'],
                        'during_rules': ['keep agents aligned'],
                        'post_checks': ['pytest'],
                        'broadcast_targets': ['build'],
                        'closure_artifacts': ['validation evidence'],
                    }
                ],
                'summary': {
                    'skill_count': 1,
                    'unmatched_path_count': 0,
                },
            },
        },
        indent=2,
        sort_keys=True,
    )
    monkeypatch.setattr(
        convergence_mod,
        '_current_checkout_payload',
        lambda _paths: {
            'checkout_root': tmp_path.as_posix(),
            'checkout_branch': 'task/demo',
            'checkout_kind': 'linked',
            'primary_root': tmp_path.as_posix(),
            'primary_expected_branch': 'dev',
        },
    )

    snapshot = convergence_mod.build_convergence_snapshot(
        paths=SimpleNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            state_root=tmp_path,
            base_dir=tmp_path / 'var' / 'agents',
        ),
        heartbeats=[],
        env={
            'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST': governance_manifest.as_posix(),
            'DI_EFFECT_CHANGED_SCOPE_AUTHORITY': 'governance_facts',
        },
    )

    assert snapshot['changed_scope']['active_skill_names'] == ['kernel-convergence']
    assert snapshot['changed_scope']['activation_obligations'] == {
        'pre_reads': ['rules/agents/agents.md'],
        'during_rules': ['keep agents aligned'],
        'post_checks': ['pytest'],
        'broadcast_targets': ['build'],
        'closure_artifacts': ['validation evidence'],
    }
    assert snapshot['changed_scope']['activation_source'] == 'governance_facts_manifest'
    assert snapshot['summary']['changed_scope_activation_skill_count'] == 1
    assert snapshot['summary']['changed_scope_activation_post_check_count'] == 1


def test_convergence_snapshot_suppresses_peer_legacy_changed_manifest_when_governance_is_authoritative(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        convergence_mod,
        '_current_checkout_payload',
        lambda _paths: {
            'checkout_root': tmp_path.as_posix(),
            'checkout_branch': 'task/demo',
            'checkout_kind': 'linked',
            'primary_root': tmp_path.as_posix(),
            'primary_expected_branch': 'dev',
        },
    )

    snapshot = convergence_mod.build_convergence_snapshot(
        paths=SimpleNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            state_root=tmp_path,
            base_dir=tmp_path / 'var' / 'agents',
        ),
        heartbeats=[
            {
                'agent_id': 'agent-1',
                'kind': 'standard',
                'age_seconds': 5,
                'checkout_root': tmp_path.as_posix(),
                'checkout_branch': 'task/demo',
                'checkout_kind': 'linked',
                'primary_root': tmp_path.as_posix(),
                'primary_expected_branch': 'dev',
                'changed_files_manifest': 'var/tmp/changed.txt',
                'governance_facts_manifest': 'var/tmp/governance.json',
                'activation_source': 'manifest',
                'active_skill_names': ['kernel-convergence'],
                'activation_obligations': {
                    'post_checks': ['pytest'],
                },
            }
        ],
        env={},
    )

    peer = snapshot['peers']['agents'][0]

    assert peer['changed_scope_authority'] == 'governance_facts'
    assert peer['governance_facts_manifest'] == 'var/tmp/governance.json'
    assert peer['active_skill_names'] == ['kernel-convergence']
    assert peer['activation_obligations'] == {
        'pre_reads': [],
        'during_rules': [],
        'post_checks': ['pytest'],
        'broadcast_targets': [],
        'closure_artifacts': [],
    }
    assert peer['activation_post_check_count'] == 1
    assert peer['activation_source'] == 'manifest'
    assert 'changed_files_manifest' not in peer


def test_convergence_snapshot_marks_stale_peer_and_missing_repo_local_mcp(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        convergence_mod,
        '_current_checkout_payload',
        lambda _paths: {
            'checkout_root': tmp_path.as_posix(),
            'checkout_branch': 'task/demo',
            'checkout_kind': 'linked',
            'primary_root': tmp_path.as_posix(),
            'primary_expected_branch': 'dev',
        },
    )

    snapshot = convergence_mod.build_convergence_snapshot(
        paths=SimpleNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            state_root=tmp_path,
            base_dir=tmp_path / 'var' / 'agents',
        ),
        heartbeats=[
            {
                'agent_id': 'agent-1',
                'kind': 'legacy',
                'age_seconds': 121,
                'checkout_root': tmp_path.as_posix(),
                'checkout_branch': 'task/demo',
                'checkout_kind': 'linked',
                'primary_root': tmp_path.as_posix(),
                'primary_expected_branch': 'dev',
            }
        ],
        env={},
    )

    assert snapshot['summary']['tracked_peers'] == 1
    assert snapshot['summary']['active_peers'] == 0
    assert snapshot['summary']['stale_peers'] == 1
    peer = snapshot['peers']['agents'][0]
    assert peer['stale'] is True
    assert any('heartbeat stale (121s)' in warning for warning in snapshot['warnings'])
    assert any(
        'Repo-local MCP config missing for ai, junie' in warning for warning in snapshot['warnings']
    )


def test_score_analyze_reports_cadence_and_push_pending():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'Task 1',
            'status': 'now',
            'files': ['a.py'],
            'priority': 1,
            'updated': time_mod.now_ts(),
            'reason': '',
            'commit_cadence_minutes': 5,
            'last_commit_ts': '2026-01-01T00:00:00Z',
            'last_push_ts': '2025-12-31T00:00:00Z',
        }
    }
    leases = {'t1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False}}
    analysis = score_mod.analyze_state(tasks, leases)
    assert any('missed commit cadence' in warning for warning in analysis['warnings'])
    assert any('Push t1 when ready' in suggestion for suggestion in analysis['suggestions'])

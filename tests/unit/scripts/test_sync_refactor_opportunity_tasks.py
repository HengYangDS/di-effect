"""Tests for scripts.maintenance.sync_refactor_opportunity_tasks."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.maintenance import sync_refactor_opportunity_tasks as sync

# ============================================================================
# Tests
# ============================================================================


def test_build_task_spec_uses_high_risk_for_destructive():
    item = {
        'id': 'abc123',
        'path': 'packages/demo.py',
        'score': 48,
        'priority': 4,
        'destructive_candidate': True,
        'action': 'split-module-destructive-candidate',
        'summary': 'demo',
        'files': ['packages/demo.py'],
    }
    spec = sync._build_task_spec(item, 'refactor-abc123')  # noqa: SLF001
    assert spec['task_id'] == 'refactor-abc123'
    assert spec['risk_budget'] == 'high'
    assert spec['priority'] == 4
    assert spec['files'] == ['packages/demo.py']


def test_build_plan_creates_and_reopens_based_on_state():
    opportunities = [
        {
            'id': 'create-id',
            'key': 'k-create',
            'path': 'packages/new_file.py',
            'score': 30,
            'trend': 'new',
            'destructive_candidate': False,
            'action': 'split-module',
            'summary': 'create',
            'files': ['packages/new_file.py'],
        },
        {
            'id': 'reopen-id',
            'key': 'k-reopen',
            'path': 'packages/existing.py',
            'score': 40,
            'trend': 'up',
            'destructive_candidate': False,
            'action': 'stabilize-boundary',
            'summary': 'reopen',
            'files': ['packages/existing.py'],
        },
        {
            'id': 'skip-open-id',
            'key': 'k-open',
            'path': 'packages/open.py',
            'score': 45,
            'trend': 'up',
            'destructive_candidate': False,
            'action': 'stabilize-boundary',
            'summary': 'skip',
            'files': ['packages/open.py'],
        },
    ]
    tasks = {
        'refactor-reopen-id': {'status': 'done'},
        'refactor-skip-open-id': {'status': 'now'},
    }
    plan = sync._build_plan(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=5,
    )
    operations = {str(item['task_id']): str(item['operation']) for item in plan}
    assert operations['refactor-create-id'] == 'create'
    assert operations['refactor-reopen-id'] == 'reopen'
    assert 'refactor-skip-open-id' not in operations


def test_build_plan_with_diagnostics_emits_filter_and_selection_traces():
    opportunities = [
        {
            'id': 'below-threshold',
            'path': 'packages/low.py',
            'score': 12,
            'trend': 'flat',
            'destructive_candidate': False,
            'action': 'stabilize-boundary',
            'summary': 'low score',
            'files': ['packages/low.py'],
        },
        {
            'id': 'open-skip',
            'path': 'packages/open.py',
            'score': 40,
            'trend': 'up',
            'destructive_candidate': False,
            'action': 'stabilize-boundary',
            'summary': 'already open',
            'files': ['packages/open.py'],
        },
        {
            'id': 'selected',
            'path': 'packages/selected.py',
            'score': 46,
            'trend': 'new',
            'destructive_candidate': False,
            'action': 'extract-shared-kernel',
            'summary': 'selected',
            'files': ['packages/selected.py'],
        },
    ]
    tasks = {'refactor-open-skip': {'status': 'next'}}
    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
    )
    assert len(plan) == 1
    selected = plan[0]
    assert selected['task_id'] == 'refactor-selected'
    assert isinstance(selected.get('selection_trace'), dict)
    assert 'utility_score' in selected
    skip_reasons = diagnostics.get('skip_reasons', {})
    assert skip_reasons.get('below_score_threshold') == 1
    assert skip_reasons.get('already_open') == 1
    skipped = diagnostics.get('skipped')
    assert isinstance(skipped, list)
    assert all(isinstance(row.get('filter_trace'), dict) for row in skipped)
    assert all('utility_score' in row for row in skipped)


def test_build_plan_with_diagnostics_prunes_stale_tasks_when_enabled():
    opportunities = [
        {
            'id': 'active',
            'path': 'packages/active.py',
            'score': 40,
            'trend': 'up',
            'destructive_candidate': False,
            'action': 'split-module',
            'summary': 'active',
            'files': ['packages/active.py'],
        }
    ]
    tasks = {
        'refactor-active': {'status': 'next', 'scope': 'refactor-evolution', 'title': 'active'},
        'refactor-stale': {'status': 'next', 'scope': 'refactor-evolution', 'title': 'stale'},
    }
    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
        prune_stale=True,
    )
    stale = [item for item in plan if str(item.get('operation')) == 'close']
    assert len(stale) == 1
    assert stale[0]['task_id'] == 'refactor-stale'
    assert diagnostics.get('stale_planned') == 1


def test_build_plan_with_diagnostics_does_not_prune_stale_tasks_by_default():
    opportunities = [
        {
            'id': 'active',
            'path': 'packages/active.py',
            'score': 40,
            'trend': 'up',
            'destructive_candidate': False,
            'action': 'split-module',
            'summary': 'active',
            'files': ['packages/active.py'],
        }
    ]
    tasks = {
        'refactor-active': {'status': 'next', 'scope': 'refactor-evolution', 'title': 'active'},
        'refactor-stale': {'status': 'next', 'scope': 'refactor-evolution', 'title': 'stale'},
    }
    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
    )
    assert not any(str(item.get('operation')) == 'close' for item in plan)
    assert diagnostics.get('stale_planned') == 0


def test_run_downgrades_apply_when_provider_operations_are_unsupported(monkeypatch, tmp_path):
    input_path = tmp_path / 'opportunities.json'
    report_path = tmp_path / 'report.json'
    input_path.write_text(json.dumps({'opportunities': []}, ensure_ascii=True), encoding='utf-8')

    monkeypatch.setattr(sync, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync,
        'provider_capabilities',
        lambda _provider: {
            'provider': 'youtrack',
            'state_supported': False,
            'operation_supported': False,
            'supported_state_providers': ['control_plane'],
            'supported_operation_providers': ['control_plane'],
            'fallback_provider': 'control_plane',
        },
    )
    monkeypatch.setattr(
        sync,
        '_build_plan_with_diagnostics',
        lambda **_kwargs: (
            [
                {
                    'operation': 'create',
                    'task_id': 'refactor-demo',
                    'title': 'Refactor: demo',
                    'score': 30,
                    'trend': 'new',
                    'destructive_candidate': False,
                    'action': 'split-module',
                    'summary': 'demo',
                    'utility_score': 30.0,
                }
            ],
            {'considered': 1},
        ),
    )
    monkeypatch.setattr(
        sync, '_apply_plan', lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError)
    )

    args = SimpleNamespace(
        opportunities_json='opportunities.json',
        report_json='report.json',
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=1,
        status='next',
        scope='refactor-evolution',
        owner='owner',
        agent='agent',
        work_provider='youtrack',
        commit_type='refactor',
        apply=True,
        prune_stale=False,
    )
    exit_code = sync._run(args)  # noqa: SLF001

    assert exit_code == 0
    payload = json.loads(report_path.read_text(encoding='utf-8'))
    assert payload['apply'] is False
    assert payload['inputs']['apply_requested'] is True
    assert payload['inputs']['apply_effective'] is False
    assert payload['inputs']['work_provider'] == 'youtrack'
    assert 'forcing dry-run' in str(payload['inputs']['apply_downgrade_reason'])


def test_resolve_work_provider_defaults_to_gitlab():
    assert sync._resolve_work_provider(SimpleNamespace()) == 'gitlab'  # noqa: SLF001
    assert sync._resolve_work_provider(SimpleNamespace(work_provider='youtrack')) == 'youtrack'  # noqa: SLF001

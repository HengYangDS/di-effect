"""Tests for scripts.maintenance.sync_refactor_opportunity_tasks."""

# ============================================================================
# Imports
# ============================================================================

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

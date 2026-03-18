"""Tests for scripts.run.run_work_tracking_state_mirror."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_work_tracking_state_mirror

# ============================================================================
# Tests
# ============================================================================


def test_build_plan_create_update_transition_and_close():
    source_state = {
        'task-create': {
            'task_id': 'task-create',
            'title': 'Create',
            'scope': 'scope-a',
            'priority': 2,
            'status': 'next',
        },
        'task-update': {
            'task_id': 'task-update',
            'title': 'Updated title',
            'scope': 'scope-b',
            'priority': 3,
            'status': 'now',
        },
    }
    target_state = {
        'task-update': {
            'task_id': 'task-update',
            'title': 'Old title',
            'scope': 'scope-b',
            'priority': 1,
            'status': 'blocked',
        },
        'task-stale': {
            'task_id': 'task-stale',
            'title': 'Stale',
            'scope': 'scope-c',
            'priority': 2,
            'status': 'next',
        },
    }
    plan = run_work_tracking_state_mirror._build_plan(  # noqa: SLF001
        source_provider='youtrack',
        target_provider='gitlab',
        source_state=source_state,
        target_state=target_state,
        prune_stale=True,
    )
    actions = [str(item.get('action')) for item in plan]
    assert actions.count('create') == 1
    assert actions.count('update') == 1
    assert actions.count('transition') == 1
    assert actions.count('close-stale') == 1


def test_apply_plan_preview_marks_actions_planned():
    plan = [
        {
            'action': 'create',
            'task_id': 'task-a',
            'payload': {
                'task_id': 'task-a',
                'title': 'Title',
                'scope': 'scope',
                'priority': 2,
                'status': 'next',
            },
        }
    ]
    actions = run_work_tracking_state_mirror._apply_plan(  # noqa: SLF001
        plan=plan,
        apply=False,
        target_provider='gitlab',
        owner='bot',
    )
    assert len(actions) == 1
    assert actions[0]['status'] == 'planned'


def test_build_task_payload_close_stale_forces_done():
    payload = run_work_tracking_state_mirror._build_task_payload(  # noqa: SLF001
        task_id='task-z',
        row={
            'task_id': 'task-z',
            'title': 'Title',
            'scope': 'scope',
            'priority': 4,
            'status': 'next',
        },
        owner='bot',
        action='close-stale',
    )
    assert payload.task_id == 'task-z'
    assert payload.status == 'done'
    assert payload.priority == 4


def test_extract_bearer_token():
    token = run_work_tracking_state_mirror._extract_bearer_token('Bearer abc123')  # noqa: SLF001
    assert token == 'abc123'


def test_derive_youtrack_base_url_from_mcp_url():
    base_url = run_work_tracking_state_mirror._derive_youtrack_base_url_from_mcp_url(  # noqa: SLF001
        'http://127.0.0.1:8089/api/mcp'
    )
    assert base_url == 'http://127.0.0.1:8089'

"""Tests for scripts.maintenance.sync_skill_evolution_tasks."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import sync_skill_evolution_tasks as sync

# ============================================================================
# Tests
# ============================================================================


def test_task_id_for_opportunity_is_stable_and_valid():
    opportunity = {
        'id': 'update:di-effect-quality-gate-triage:quality-gates',
        'domain': 'quality-gates',
    }
    first = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    second = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    assert first == second
    assert first.startswith('skill-opp-quality-gates-')


def test_build_plan_creates_and_reopens_with_dedupe_and_limit():
    opportunities = [
        {
            'id': 'update:di-effect-quality-gate-triage:quality-gates',
            'domain': 'quality-gates',
            'action': 'update',
            'target_skill': 'di-effect-quality-gate-triage',
            'score': 60,
            'trend': 'up',
            'rationale': 'gate failures recurring',
        },
        {
            'id': 'create:di-effect-foo:docs-governance',
            'domain': 'docs-governance',
            'action': 'create',
            'suggested_skill_name': 'di-effect-foo',
            'score': 48,
            'trend': 'new',
            'rationale': 'revisit signals',
        },
        {
            'id': 'create:di-effect-bar:mcp-profile',
            'domain': 'mcp-profile',
            'action': 'create',
            'suggested_skill_name': 'di-effect-bar',
            'score': 22,
            'trend': 'flat',
            'rationale': 'low signal',
        },
    ]
    done_task_id = sync._task_id_for_opportunity(opportunities[0])  # noqa: SLF001
    open_task_id = sync._task_id_for_opportunity(opportunities[2])  # noqa: SLF001
    tasks = {
        done_task_id: {'status': 'done'},
        open_task_id: {'status': 'next'},
    }

    plan = sync._build_plan(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=2,
    )

    assert len(plan) == 2
    assert plan[0]['operation'] == 'reopen'
    assert plan[0]['task_id'] == done_task_id
    assert plan[1]['operation'] == 'create'
    assert plan[1]['task_id'] == sync._task_id_for_opportunity(opportunities[1])  # noqa: SLF001


def test_build_task_spec_sets_priority_and_candidate_files():
    opportunity = {
        'id': 'create:di-effect-skill-evolution-ops:skills-platform',
        'domain': 'skills-platform',
        'action': 'create',
        'suggested_skill_name': 'di-effect-skill-evolution-ops',
        'score': 82,
        'trend': 'new',
        'rationale': 'persistent skill platform friction',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    spec = sync._build_task_spec(opportunity, task_id)  # noqa: SLF001

    assert spec['priority'] == 5
    assert 'skills/di-effect-skill-evolution-ops/SKILL.md' in spec['files']
    assert spec['task_id'] == task_id


def test_preview_actions_marks_plan_as_planned():
    plan = [
        {
            'operation': 'create',
            'task_id': 'skill-opp-demo-12345678',
            'opportunity_id': 'create:demo:docs-governance',
            'domain': 'docs-governance',
            'score': 42,
            'priority': 3,
            'title': 'skill opportunity: create `demo` (docs-governance)',
        }
    ]
    actions = sync._preview_actions(plan)  # noqa: SLF001
    assert len(actions) == 1
    assert actions[0]['status'] == 'planned'
    assert actions[0]['task_id'] == 'skill-opp-demo-12345678'

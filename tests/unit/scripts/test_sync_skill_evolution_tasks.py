"""Tests for scripts.maintenance.sync_skill_evolution_tasks."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from types import SimpleNamespace

from scripts.maintenance import skill_opportunity_sync_support as sync_support
from scripts.maintenance import sync_skill_evolution_tasks as sync

# ============================================================================
# Tests
# ============================================================================


def test_wrapper_exports_are_static_aliases():
    assert sync._task_id_for_opportunity is sync_support._task_id_for_opportunity
    assert sync._resolve_thresholds is sync_support._resolve_thresholds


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
            'priority_score': 70,
            'confidence': 0.72,
            'expected_roi': 0.55,
            'trend': 'up',
            'rationale': 'gate failures recurring',
        },
        {
            'id': 'create:di-effect-foo:docs-governance',
            'domain': 'docs-governance',
            'action': 'create',
            'suggested_skill_name': 'di-effect-foo',
            'score': 48,
            'priority_score': 52,
            'confidence': 0.66,
            'expected_roi': 0.41,
            'trend': 'new',
            'rationale': 'revisit signals',
        },
        {
            'id': 'create:di-effect-bar:mcp-profile',
            'domain': 'mcp-profile',
            'action': 'create',
            'suggested_skill_name': 'di-effect-bar',
            'score': 22,
            'priority_score': 24,
            'confidence': 0.40,
            'expected_roi': 0.15,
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

    plan, _ = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=2,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=2,
    )

    assert len(plan) == 2
    assert plan[0]['operation'] == 'reopen'
    assert plan[0]['task_id'] == done_task_id
    assert plan[1]['operation'] == 'create'
    assert plan[1]['task_id'] == sync._task_id_for_opportunity(opportunities[1])  # noqa: SLF001
    assert isinstance(plan[0].get('selection_trace'), dict)
    assert isinstance(plan[1].get('selection_trace'), dict)
    assert float(plan[0].get('utility_score', 0.0)) > 0.0
    assert float(plan[1].get('utility_score', 0.0)) > 0.0


def test_build_task_spec_sets_priority_and_candidate_files():
    opportunity = {
        'id': 'create:di-effect-skill-evolution-ops:skills-platform',
        'domain': 'skills-platform',
        'action': 'create',
        'suggested_skill_name': 'di-effect-skill-evolution-ops',
        'score': 82,
        'priority_score': 88,
        'confidence': 0.84,
        'expected_roi': 0.63,
        'trend': 'new',
        'rationale': 'persistent skill platform friction',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    spec = sync._build_task_spec(opportunity, task_id)  # noqa: SLF001

    assert spec['priority'] == 5
    assert int(spec['priority_score']) == 88
    assert float(spec['confidence']) == 0.84
    assert float(spec['expected_roi']) == 0.63
    assert float(spec['utility_score']) == 88.0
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
            'priority_score': 44,
            'confidence': 0.61,
            'expected_roi': 0.42,
            'priority': 3,
            'title': 'skill opportunity: create `demo` (docs-governance)',
        }
    ]
    actions = sync._preview_actions(plan)  # noqa: SLF001
    assert len(actions) == 1
    assert actions[0]['status'] == 'planned'
    assert actions[0]['task_id'] == 'skill-opp-demo-12345678'
    assert float(actions[0]['utility_score']) == 44.0


def test_build_plan_applies_confidence_and_roi_thresholds():
    opportunities = [
        {
            'id': 'create:di-effect-low-1:docs-governance',
            'domain': 'docs-governance',
            'action': 'create',
            'suggested_skill_name': 'di-effect-low-1',
            'score': 60,
            'priority_score': 66,
            'confidence': 0.30,
            'expected_roi': 0.60,
            'trend': 'new',
            'rationale': 'insufficient confidence',
        },
        {
            'id': 'create:di-effect-low-2:mcp-profile',
            'domain': 'mcp-profile',
            'action': 'create',
            'suggested_skill_name': 'di-effect-low-2',
            'score': 60,
            'priority_score': 66,
            'confidence': 0.70,
            'expected_roi': 0.10,
            'trend': 'new',
            'rationale': 'insufficient roi',
        },
        {
            'id': 'create:di-effect-ok:skills-platform',
            'domain': 'skills-platform',
            'action': 'create',
            'suggested_skill_name': 'di-effect-ok',
            'score': 60,
            'priority_score': 66,
            'confidence': 0.70,
            'expected_roi': 0.55,
            'trend': 'new',
            'rationale': 'valid',
        },
    ]
    plan, _ = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
    )
    assert len(plan) == 1
    assert plan[0]['opportunity_id'] == 'create:di-effect-ok:skills-platform'


def test_build_plan_skips_create_when_promotion_not_ready():
    opportunities = [
        {
            'id': 'create:di-effect-emerging:emerging',
            'domain': 'emerging',
            'action': 'create',
            'suggested_skill_name': 'di-effect-emerging',
            'score': 70,
            'priority_score': 72,
            'confidence': 0.70,
            'expected_roi': 0.50,
            'promotion_ready': False,
            'stability_runs': 1,
            'trend': 'new',
            'rationale': 'first run dynamic signal',
        }
    ]
    plan, _ = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
    )
    assert plan == []


def test_build_plan_with_diagnostics_tracks_skip_reasons_and_canary_limit():
    opportunities = [
        {
            'id': 'create:di-effect-canary-1:docs-governance',
            'domain': 'docs-governance',
            'action': 'create',
            'suggested_skill_name': 'di-effect-canary-1',
            'score': 80,
            'priority_score': 82,
            'confidence': 0.80,
            'expected_roi': 0.70,
            'trend': 'new',
            'promotion_ready': True,
            'rationale': 'first create candidate',
        },
        {
            'id': 'create:di-effect-canary-2:docs-governance',
            'domain': 'docs-governance',
            'action': 'create',
            'suggested_skill_name': 'di-effect-canary-2',
            'score': 79,
            'priority_score': 81,
            'confidence': 0.79,
            'expected_roi': 0.68,
            'trend': 'new',
            'promotion_ready': True,
            'rationale': 'second create candidate',
        },
        {
            'id': 'update:di-effect-quality-gate-triage:quality-gates',
            'domain': 'quality-gates',
            'action': 'update',
            'target_skill': 'di-effect-quality-gate-triage',
            'score': 12,
            'priority_score': 18,
            'confidence': 0.40,
            'expected_roi': 0.20,
            'trend': 'flat',
            'rationale': 'below thresholds',
        },
    ]
    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=5,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='canary',
        canary_create_limit=1,
    )
    assert len(plan) == 1
    assert plan[0]['operation'] == 'create'
    assert diagnostics['skip_reasons']['canary_create_limited'] == 1
    assert diagnostics['skip_reasons']['below_score_threshold'] == 1
    assert diagnostics['canary_create_planned'] == 1
    skipped_rows = diagnostics.get('skipped')
    assert isinstance(skipped_rows, list)
    assert all(isinstance(row.get('filter_trace'), dict) for row in skipped_rows)
    assert all('utility_score' in row for row in skipped_rows)


def test_build_plan_refreshes_open_task_when_material_fields_drift():
    opportunity = {
        'id': 'update:di-effect-quality-gate-triage:quality-gates',
        'domain': 'quality-gates',
        'action': 'update',
        'target_skill': 'di-effect-quality-gate-triage',
        'score': 60,
        'priority_score': 70,
        'confidence': 0.72,
        'expected_roi': 0.55,
        'trend': 'up',
        'rationale': 'gate failures recurring',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=[opportunity],
        tasks={
            task_id: {
                'status': 'next',
                'title': 'stale title',
                'scope': 'skills-evolution',
                'priority': 1,
            }
        },
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )

    assert len(plan) == 1
    assert plan[0]['operation'] == 'refresh'
    assert plan[0]['task_id'] == task_id
    assert plan[0]['refresh_fields'] == ['title', 'priority']
    assert diagnostics['refresh_planned'] == 1


def test_build_plan_skips_open_task_when_material_fields_match():
    opportunity = {
        'id': 'update:di-effect-quality-gate-triage:quality-gates',
        'domain': 'quality-gates',
        'action': 'update',
        'target_skill': 'di-effect-quality-gate-triage',
        'score': 60,
        'priority_score': 70,
        'confidence': 0.72,
        'expected_roi': 0.55,
        'trend': 'up',
        'rationale': 'gate failures recurring',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    matching_spec = sync._build_task_spec(  # noqa: SLF001
        opportunity,
        task_id,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )
    tasks = {
        task_id: {
            'status': 'next',
            'title': matching_spec['title'],
            'goal': matching_spec['goal'],
            'scope': matching_spec['scope'],
            'priority': matching_spec['priority'],
            'acceptance': matching_spec['acceptance'],
            'risk_budget': matching_spec['risk_budget'],
            'responsible_agent_id': matching_spec['responsible_agent_id'],
            'commit_type': matching_spec['commit_type'],
            'files': matching_spec['files'],
        }
    }

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=[opportunity],
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )

    assert plan == []
    assert diagnostics['skip_reasons']['already_open'] == 1
    assert diagnostics['refresh_planned'] == 0


def test_build_plan_refreshes_stale_open_task_when_material_fields_match():
    opportunity = {
        'id': 'update:di-effect-quality-gate-triage:quality-gates',
        'domain': 'quality-gates',
        'action': 'update',
        'target_skill': 'di-effect-quality-gate-triage',
        'score': 60,
        'priority_score': 70,
        'confidence': 0.72,
        'expected_roi': 0.55,
        'trend': 'up',
        'rationale': 'gate failures recurring',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    matching_spec = sync._build_task_spec(  # noqa: SLF001
        opportunity,
        task_id,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )
    tasks = {
        task_id: {
            'status': 'next',
            'title': matching_spec['title'],
            'goal': matching_spec['goal'],
            'scope': matching_spec['scope'],
            'priority': matching_spec['priority'],
            'acceptance': matching_spec['acceptance'],
            'risk_budget': matching_spec['risk_budget'],
            'responsible_agent_id': matching_spec['responsible_agent_id'],
            'commit_type': matching_spec['commit_type'],
            'files': matching_spec['files'],
            'updated': '2000-01-01T00:00:00Z',
        }
    }

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=[opportunity],
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )

    assert len(plan) == 1
    assert plan[0]['operation'] == 'refresh'
    assert plan[0]['refresh_fields'] == ['stale_open_task']
    assert diagnostics['refresh_planned'] == 1
    assert diagnostics['stale_refresh_planned'] == 1
    details = plan[0]['selection_trace']['details']
    assert details['stale_task_activity_source'] == 'updated'
    assert float(details['stale_task_age_hours']) >= float(sync.OPEN_TASK_STALE_HOURS_DEFAULT)


def test_build_plan_does_not_refresh_recent_now_task_when_material_fields_match():
    opportunity = {
        'id': 'update:di-effect-quality-gate-triage:quality-gates',
        'domain': 'quality-gates',
        'action': 'update',
        'target_skill': 'di-effect-quality-gate-triage',
        'score': 60,
        'priority_score': 70,
        'confidence': 0.72,
        'expected_roi': 0.55,
        'trend': 'up',
        'rationale': 'gate failures recurring',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    matching_spec = sync._build_task_spec(  # noqa: SLF001
        opportunity,
        task_id,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )
    recent_updated = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    tasks = {
        task_id: {
            'status': 'now',
            'title': matching_spec['title'],
            'goal': matching_spec['goal'],
            'scope': matching_spec['scope'],
            'priority': matching_spec['priority'],
            'acceptance': matching_spec['acceptance'],
            'risk_budget': matching_spec['risk_budget'],
            'responsible_agent_id': matching_spec['responsible_agent_id'],
            'commit_type': matching_spec['commit_type'],
            'files': matching_spec['files'],
            'updated': recent_updated,
        }
    }

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=[opportunity],
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )

    assert plan == []
    assert diagnostics['skip_reasons']['already_open'] == 1
    assert diagnostics['refresh_planned'] == 0
    assert diagnostics['stale_refresh_planned'] == 0


def test_build_plan_ignores_goal_metric_drift_for_open_tasks():
    opportunity = {
        'id': 'update:di-effect-quality-gate-triage:quality-gates',
        'domain': 'quality-gates',
        'action': 'update',
        'target_skill': 'di-effect-quality-gate-triage',
        'score': 90,
        'priority_score': 95,
        'confidence': 0.85,
        'expected_roi': 0.60,
        'trend': 'up',
        'stability_runs': 9,
        'rationale': 'gate failures recurring',
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    matching_spec = sync._build_task_spec(  # noqa: SLF001
        opportunity,
        task_id,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )
    older_goal = (
        'Resolve opportunity update:di-effect-quality-gate-triage:quality-gates: '
        'domain=quality-gates, action=update, score=61, priority=70, confidence=0.72, '
        'roi=0.55, trend=flat, runs=3, ready=True. Rationale: '
        'gate failures recurring, task_hits=12, conflict_penalty=4'
    )
    tasks = {
        task_id: {
            'status': 'next',
            'title': matching_spec['title'],
            'goal': older_goal,
            'scope': matching_spec['scope'],
            'priority': matching_spec['priority'],
            'acceptance': matching_spec['acceptance'],
            'risk_budget': matching_spec['risk_budget'],
            'responsible_agent_id': matching_spec['responsible_agent_id'],
            'commit_type': matching_spec['commit_type'],
            'files': matching_spec['files'],
        }
    }

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=[opportunity],
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
        apply_mode='full',
        canary_create_limit=3,
        scope='skills-evolution',
        risk_budget='low',
        owner='skill-evolution-bot',
        commit_type='docs',
    )

    assert plan == []
    assert diagnostics['skip_reasons']['already_open'] == 1
    assert diagnostics['refresh_planned'] == 0


def test_apply_plan_refreshes_open_tasks(monkeypatch):
    calls = []

    def _fake_update(item, args):  # noqa: ANN001
        calls.append((item['task_id'], args.scope))
        return 0

    monkeypatch.setattr(sync, '_run_task_update', _fake_update)
    plan = [
        {
            'operation': 'refresh',
            'task_id': 'skill-opp-demo-12345678',
            'opportunity_id': 'update:demo:test',
            'domain': 'demo',
            'score': 42,
            'priority_score': 44,
            'confidence': 0.7,
            'expected_roi': 0.5,
            'priority': 3,
            'title': 'demo',
            'refresh_fields': ['priority'],
        }
    ]

    actions = sync._apply_plan(  # noqa: SLF001
        plan,
        SimpleNamespace(scope='skills-evolution'),
    )

    assert calls == [('skill-opp-demo-12345678', 'skills-evolution')]
    assert actions[0]['status'] == 'refreshed'
    assert actions[0]['refresh_fields'] == ['priority']


def test_resolve_thresholds_prefers_cli_then_policy_then_default():
    policy_payload = {
        'thresholds': {
            'min_priority_score': 31,
            'min_confidence': 0.61,
            'min_expected_roi': 0.44,
        }
    }
    args = type(
        'Args',
        (),
        {
            'min_priority_score': None,
            'min_confidence': None,
            'min_expected_roi': None,
        },
    )()
    resolved = sync._resolve_thresholds(args=args, policy_payload=policy_payload)  # noqa: SLF001
    assert resolved['min_priority_score'] == 31
    assert resolved['min_confidence'] == 0.61
    assert resolved['min_expected_roi'] == 0.44
    assert resolved['sources']['min_priority_score'] == 'policy'

    args.min_priority_score = 27
    args.min_confidence = 0.52
    args.min_expected_roi = 0.33
    resolved_cli = sync._resolve_thresholds(args=args, policy_payload=policy_payload)  # noqa: SLF001
    assert resolved_cli['min_priority_score'] == 27
    assert resolved_cli['min_confidence'] == 0.52
    assert resolved_cli['min_expected_roi'] == 0.33
    assert resolved_cli['sources']['min_confidence'] == 'cli'

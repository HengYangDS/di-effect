"""Tests for scripts.maintenance.sync_skill_evolution_tasks."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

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

    plan = sync._build_plan(  # noqa: SLF001
        opportunities=opportunities,
        tasks=tasks,
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=2,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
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
    plan = sync._build_plan(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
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
    plan = sync._build_plan(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=3,
        min_priority_score=20,
        min_confidence=0.45,
        min_expected_roi=0.25,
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


def test_run_downgrades_apply_when_provider_operations_are_unsupported(monkeypatch, tmp_path):
    input_path = tmp_path / 'opportunities.json'
    policy_path = tmp_path / 'policy.json'
    report_path = tmp_path / 'report.json'
    input_path.write_text(json.dumps({'opportunities': []}, ensure_ascii=True), encoding='utf-8')
    policy_path.write_text(json.dumps({}, ensure_ascii=True), encoding='utf-8')

    monkeypatch.setattr(sync, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync,
        'provider_capabilities',
        lambda _provider: {
            'provider': 'gitlab',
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
                    'task_id': 'skill-opp-demo-12345678',
                    'opportunity_id': 'create:demo:test',
                    'domain': 'demo',
                    'score': 42,
                    'priority_score': 44,
                    'confidence': 0.7,
                    'expected_roi': 0.5,
                    'priority': 3,
                    'title': 'demo',
                }
            ],
            {'considered': 1, 'skipped_total': 0},
        ),
    )
    monkeypatch.setattr(
        sync, '_apply_plan', lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError)
    )

    args = SimpleNamespace(
        opportunities_json='opportunities.json',
        report_json='report.json',
        score_threshold=20,
        reactivate_threshold=35,
        max_actions=1,
        min_priority_score=None,
        min_confidence=None,
        min_expected_roi=None,
        policy_json='policy.json',
        apply_mode='full',
        canary_create_limit=1,
        status='next',
        scope='skills-evolution',
        risk_budget='low',
        owner='owner',
        agent='agent',
        work_provider='gitlab',
        commit_type='docs',
        apply=True,
    )
    exit_code = sync._run(args)  # noqa: SLF001

    assert exit_code == 0
    payload = json.loads(report_path.read_text(encoding='utf-8'))
    assert payload['apply'] is False
    assert payload['inputs']['apply_requested'] is True
    assert payload['inputs']['apply_effective'] is False
    assert payload['inputs']['work_provider'] == 'gitlab'
    assert 'forcing dry-run' in str(payload['inputs']['apply_downgrade_reason'])


def test_resolve_work_provider_defaults_to_gitlab():
    assert sync._resolve_work_provider(SimpleNamespace()) == 'gitlab'  # noqa: SLF001
    assert sync._resolve_work_provider(SimpleNamespace(work_provider='youtrack')) == 'youtrack'  # noqa: SLF001

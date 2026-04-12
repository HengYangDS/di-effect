"""Tests for scripts.maintenance.sync_refactor_opportunity_tasks."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import sync_refactor_opportunity_tasks as sync
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file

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


def test_build_task_spec_surfaces_sync_destructive_candidate_from_primary_action():
    item = {
        'id': 'mixed123',
        'path': 'packages/mixed_demo.py',
        'score': 48,
        'priority': 4,
        'destructive_candidate': True,
        'action': 'split-module',
        'summary': 'mixed demo',
        'files': ['packages/mixed_demo.py'],
        'signal_rows': [
            {
                'type': 'solid_srp_breach',
                'score': 50,
                'action': 'split-by-responsibility-destructive',
                'destructive_candidate': True,
            },
            {
                'type': 'module_size',
                'score': 30,
                'action': 'split-module',
                'destructive_candidate': False,
            },
        ],
    }
    spec = sync._build_task_spec(item, 'refactor-mixed123')  # noqa: SLF001
    assert spec['destructive_candidate'] is True
    assert spec['sync_destructive_candidate'] is False
    assert spec['risk_budget'] == 'high'


def test_build_task_spec_frontloads_chronicle_compaction_context():
    item = {
        'id': 'compaction123',
        'path': 'packages/demo.py',
        'score': 16,
        'priority': 1,
        'destructive_candidate': False,
        'action': 'extract-shared-kernel',
        'summary': 'demo',
        'signals': ['chronicle_compaction_required'],
        'details': {
            'chronicle_compaction_required': {
                'subject_ids': ['repo.kernel'],
                'transition_ids': ['transition.commit.repo.kernel'],
                'reuse_decisions': ['extract'],
            }
        },
        'files': ['packages/demo.py'],
    }

    spec = sync._build_task_spec(item, 'refactor-compaction123')  # noqa: SLF001

    assert spec['priority'] == 3
    assert spec['risk_budget'] == 'medium'
    assert spec['kernel_compaction_frontload'] is True
    assert spec['compaction_required'] is True
    assert spec['transition_reuse_decisions'] == ['extract']
    assert spec['subject_ids'] == ['repo.kernel']
    assert spec['transition_ids'] == ['transition.commit.repo.kernel']
    acceptance = ' '.join(str(row) for row in spec['acceptance'])
    assert 'one canonical shared kernel' in acceptance


def test_run_task_update_passes_kernel_compaction_metadata_to_work_provider(monkeypatch):
    captured = {}

    def _fake_update(payload, provider=None):  # noqa: ANN001
        captured['provider'] = provider
        captured['payload'] = payload
        return 0

    monkeypatch.setattr(sync, 'update_work_item', _fake_update)
    monkeypatch.setattr(sync, '_resolve_work_provider', lambda _args: 'control_plane')

    item = {
        'task_id': 'refactor-kernel',
        'title': 'Refactor: packages/kernel.py',
        'goal': 'Extract shared kernel',
        'acceptance': ['One kernel remains'],
        'risk_budget': 'medium',
        'priority': 3,
        'files': ['packages/kernel.py'],
        'recommended_lane': 'kernel',
        'kernel_compaction_frontload': True,
        'compaction_required': True,
        'transition_reuse_decisions': ['extract'],
        'subject_ids': ['repo.kernel'],
        'transition_ids': ['transition.commit.repo.kernel'],
    }
    args = SimpleNamespace(
        agent='agent-1',
        scope='refactor-evolution',
        owner='agent-1',
        commit_type='refactor',
    )

    assert sync._run_task_update(item, args) == 0  # noqa: SLF001
    assert captured['provider'] == 'control_plane'
    assert captured['payload'].recommended_lane == 'kernel'
    assert captured['payload'].kernel_compaction_frontload is True
    assert captured['payload'].compaction_required is True
    assert captured['payload'].transition_reuse_decisions == ['extract']
    assert captured['payload'].subject_ids == ['repo.kernel']
    assert captured['payload'].transition_ids == ['transition.commit.repo.kernel']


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
    plan, _ = sync._build_plan_with_diagnostics(  # noqa: SLF001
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


def test_build_plan_frontloads_chronicle_compaction_below_default_threshold():
    opportunities = [
        {
            'id': 'compaction-id',
            'path': 'packages/compaction.py',
            'score': 16,
            'trend': 'flat',
            'destructive_candidate': False,
            'action': 'extract-shared-kernel',
            'summary': 'frontload kernel extract',
            'signals': ['chronicle_compaction_required'],
            'details': {
                'subject_ids': ['repo.kernel'],
                'transition_ids': ['transition.commit.repo.kernel'],
                'reuse_decisions': ['extract'],
            },
            'files': ['packages/compaction.py'],
        }
    ]

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
    )

    assert diagnostics['skip_reasons'] == {}
    assert len(plan) == 1
    item = plan[0]
    assert item['operation'] == 'create'
    assert item['priority'] == 3
    assert item['kernel_compaction_frontload'] is True
    trace = item['selection_trace']
    assert 'kernel_compaction_frontload' in trace['selected_by']
    assert trace['details']['effective_score_threshold'] == 16
    assert trace['details']['effective_min_utility_score'] == 16.0


def test_build_plan_reopens_done_task_for_kernel_compaction_without_trend_bump():
    opportunity = {
        'id': 'compaction-reopen-id',
        'path': 'packages/reopen.py',
        'score': 16,
        'trend': 'flat',
        'destructive_candidate': False,
        'action': 'extract-shared-kernel',
        'summary': 'kernel compaction still unresolved',
        'signals': ['chronicle_compaction_required'],
        'details': {
            'subject_ids': ['repo.kernel'],
            'transition_ids': ['transition.commit.repo.kernel'],
            'reuse_decisions': ['extract'],
        },
        'files': ['packages/reopen.py'],
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001

    plan, _ = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=[opportunity],
        tasks={task_id: {'status': 'done'}},
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
    )

    assert len(plan) == 1
    assert plan[0]['operation'] == 'reopen'
    assert plan[0]['task_id'] == task_id
    assert plan[0]['selection_trace']['details']['kernel_compaction_frontload'] is True


def test_build_plan_frontloads_kernel_compaction_before_higher_score_items():
    opportunities = [
        {
            'id': 'high-score',
            'path': 'packages/high_score.py',
            'score': 60,
            'trend': 'new',
            'destructive_candidate': False,
            'action': 'unify-shared-substrate',
            'summary': 'high score but not compaction',
            'files': ['packages/high_score.py'],
        },
        {
            'id': 'kernel-frontload',
            'path': 'packages/kernel_frontload.py',
            'score': 16,
            'trend': 'flat',
            'destructive_candidate': False,
            'action': 'extract-shared-kernel',
            'summary': 'must frontload compaction',
            'signals': ['chronicle_compaction_required'],
            'details': {
                'chronicle_compaction_required': {
                    'subject_ids': ['repo.kernel'],
                    'transition_ids': ['transition.commit.repo.kernel'],
                    'reuse_decisions': ['extract'],
                }
            },
            'files': ['packages/kernel_frontload.py'],
        },
    ]

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=1,
    )

    assert diagnostics['skip_reasons']['max_actions_reached'] == 1
    assert len(plan) == 1
    assert plan[0]['task_id'] == 'refactor-kernel-frontload'
    assert plan[0]['kernel_compaction_frontload'] is True


def test_build_plan_uses_selected_action_for_destructive_create_limit():
    opportunities = [
        {
            'id': 'destructive-1',
            'path': 'packages/destructive_one.py',
            'score': 60,
            'trend': 'new',
            'destructive_candidate': True,
            'action': 'split-module-destructive-candidate',
            'summary': 'destructive one',
            'files': ['packages/destructive_one.py'],
            'signal_rows': [
                {
                    'type': 'module_size',
                    'score': 60,
                    'action': 'split-module-destructive-candidate',
                    'destructive_candidate': True,
                }
            ],
        },
        {
            'id': 'mixed-safe-primary',
            'path': 'packages/mixed_safe.py',
            'score': 55,
            'trend': 'new',
            'destructive_candidate': True,
            'action': 'split-module',
            'summary': 'mixed but safe primary',
            'files': ['packages/mixed_safe.py'],
            'signal_rows': [
                {
                    'type': 'solid_srp_breach',
                    'score': 56,
                    'action': 'split-by-responsibility-destructive',
                    'destructive_candidate': True,
                },
                {
                    'type': 'module_size',
                    'score': 30,
                    'action': 'split-module',
                    'destructive_candidate': False,
                },
            ],
        },
        {
            'id': 'destructive-2',
            'path': 'packages/destructive_two.py',
            'score': 50,
            'trend': 'new',
            'destructive_candidate': True,
            'action': 'split-module-destructive-candidate',
            'summary': 'destructive two',
            'files': ['packages/destructive_two.py'],
            'signal_rows': [
                {
                    'type': 'module_size',
                    'score': 50,
                    'action': 'split-module-destructive-candidate',
                    'destructive_candidate': True,
                }
            ],
        },
    ]

    plan, diagnostics = sync._build_plan_with_diagnostics(  # noqa: SLF001
        opportunities=opportunities,
        tasks={},
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
        destructive_create_limit=1,
    )

    assert [item['task_id'] for item in plan] == [
        'refactor-destructive-1',
        'refactor-mixed-safe-primary',
    ]
    assert plan[0]['sync_destructive_candidate'] is True
    assert plan[1]['sync_destructive_candidate'] is False
    assert diagnostics['destructive_create_planned'] == 1
    assert diagnostics['skip_reasons']['destructive_create_limited'] == 1


def test_build_plan_refreshes_open_task_when_material_fields_drift():
    opportunity = {
        'id': 'refresh-id',
        'key': 'k-refresh',
        'path': 'packages/refresh.py',
        'score': 46,
        'trend': 'up',
        'destructive_candidate': False,
        'action': 'split-module',
        'summary': 'refresh drift',
        'goal': 'Improve maintainability and reuse for packages/refresh.py via split-module.',
        'files': ['packages/refresh.py'],
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    matching_spec = sync._build_task_spec(  # noqa: SLF001
        opportunity,
        task_id,
        scope='refactor-evolution',
        owner='refactor-evolution-bot',
        commit_type='refactor',
    )
    tasks = {
        task_id: {
            'status': 'next',
            'title': 'stale title',
            'goal': matching_spec['goal'],
            'scope': matching_spec['scope'],
            'priority': 1,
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
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
        scope='refactor-evolution',
        owner='refactor-evolution-bot',
        commit_type='refactor',
    )

    assert len(plan) == 1
    assert plan[0]['operation'] == 'refresh'
    assert plan[0]['task_id'] == task_id
    assert plan[0]['refresh_fields'] == ['title', 'priority']
    assert diagnostics['refresh_planned'] == 1


def test_build_plan_skips_open_task_when_material_fields_match():
    opportunity = {
        'id': 'open-match-id',
        'key': 'k-open-match',
        'path': 'packages/open_match.py',
        'score': 44,
        'trend': 'up',
        'destructive_candidate': False,
        'action': 'stabilize-boundary',
        'summary': 'already open',
        'goal': 'Improve maintainability and reuse for packages/open_match.py via stabilize-boundary.',
        'files': ['packages/open_match.py'],
    }
    task_id = sync._task_id_for_opportunity(opportunity)  # noqa: SLF001
    matching_spec = sync._build_task_spec(  # noqa: SLF001
        opportunity,
        task_id,
        scope='refactor-evolution',
        owner='refactor-evolution-bot',
        commit_type='refactor',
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
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=4,
        scope='refactor-evolution',
        owner='refactor-evolution-bot',
        commit_type='refactor',
    )

    assert plan == []
    assert diagnostics['skip_reasons']['already_open'] == 1
    assert diagnostics['refresh_planned'] == 0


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
    policy_path = tmp_path / 'policy.json'
    report_path = tmp_path / 'report.json'
    write_json_document_file(input_path, {'opportunities': []}, indent=None, ensure_ascii=True)
    write_json_document_file(policy_path, {}, indent=None, ensure_ascii=True)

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
        policy_json='policy.json',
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
    payload = load_json_mapping_file(report_path)
    assert payload['apply'] is False
    assert payload['inputs']['apply_requested'] is True
    assert payload['inputs']['apply_effective'] is False
    assert payload['inputs']['work_provider'] == 'youtrack'
    assert 'forcing dry-run' in str(payload['inputs']['apply_downgrade_reason'])


def test_run_downgrades_apply_when_provider_state_bootstrap_fails(monkeypatch, tmp_path):
    input_path = tmp_path / 'opportunities.json'
    policy_path = tmp_path / 'policy.json'
    report_path = tmp_path / 'report.json'
    write_json_document_file(input_path, {'opportunities': []}, indent=None, ensure_ascii=True)
    write_json_document_file(policy_path, {}, indent=None, ensure_ascii=True)

    monkeypatch.setattr(sync, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync,
        'provider_capabilities',
        lambda _provider: {
            'provider': 'gitlab',
            'state_supported': True,
            'operation_supported': True,
            'supported_state_providers': ['gitlab'],
            'supported_operation_providers': ['gitlab'],
            'fallback_provider': 'gitlab',
        },
    )
    monkeypatch.setattr(
        sync,
        'load_work_item_state',
        lambda **_kwargs: (
            {},
            {
                'state_error': 'Task adapter provider environment is missing',
                'state_error_category': 'missing_env',
            },
        ),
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
            {'considered': 1, 'skipped_total': 0},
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
        policy_json='policy.json',
        status='next',
        scope='refactor-evolution',
        owner='owner',
        agent='agent',
        work_provider='gitlab',
        commit_type='refactor',
        apply=True,
        prune_stale=False,
    )
    exit_code = sync._run(args)  # noqa: SLF001

    assert exit_code == 0
    payload = load_json_mapping_file(report_path)
    assert payload['apply'] is False
    assert payload['inputs']['apply_requested'] is True
    assert payload['inputs']['apply_effective'] is False
    assert payload['inputs']['provider_state_metadata']['state_error_category'] == 'missing_env'
    assert 'state bootstrap is unavailable' in str(payload['inputs']['apply_downgrade_reason'])


def test_apply_plan_refreshes_open_tasks(monkeypatch):
    calls = []

    def _fake_update(item, args):  # noqa: ANN001
        calls.append((item['task_id'], args.scope))
        return 0

    monkeypatch.setattr(sync, '_run_task_update', _fake_update)
    plan = [
        {
            'operation': 'refresh',
            'task_id': 'refactor-refresh-id',
            'opportunity_id': 'refresh-id',
            'domain': 'quality-gates',
            'score': 46,
            'priority': 4,
            'title': 'Refactor: packages/refresh.py',
            'refresh_fields': ['priority'],
        }
    ]

    actions = sync._apply_plan(  # noqa: SLF001
        plan,
        SimpleNamespace(scope='refactor-evolution'),
    )

    assert calls == [('refactor-refresh-id', 'refactor-evolution')]
    assert actions[0]['status'] == 'refreshed'
    assert actions[0]['refresh_fields'] == ['priority']


def test_resolve_work_provider_defaults_to_ready_control_plane(monkeypatch):
    statuses = {
        None: {
            'provider': 'youtrack',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'adapter_only': False,
            'ready': False,
        },
        'control_plane': {
            'provider': 'control_plane',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': [],
            'missing_env': [],
            'adapter_only': True,
            'ready': True,
        },
        'gitlab': {
            'provider': 'gitlab',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': ['DI_EFFECT_GITLAB_TOKEN'],
            'missing_env': ['DI_EFFECT_GITLAB_TOKEN'],
            'adapter_only': True,
            'ready': False,
        },
        'youtrack': {
            'provider': 'youtrack',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'adapter_only': False,
            'ready': False,
        },
    }

    monkeypatch.setattr(
        sync,
        'resolve_work_provider_status',
        lambda provider=None: dict(statuses[provider]),
    )

    payload = sync._resolve_work_provider_status(SimpleNamespace())  # noqa: SLF001
    assert payload['provider'] == 'control_plane'
    assert payload['requested_provider'] == 'auto'
    assert payload['resolution'] == 'auto_ready'
    assert payload['resolution_reason'] == 'local_first_control_plane'
    assert sync._resolve_work_provider(SimpleNamespace()) == 'control_plane'  # noqa: SLF001


def test_resolve_work_provider_preserves_explicit_provider(monkeypatch):
    monkeypatch.setattr(
        sync,
        'resolve_work_provider_status',
        lambda provider=None: {
            'provider': provider or 'youtrack',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': [],
            'missing_env': [],
            'adapter_only': provider == 'control_plane',
            'ready': True,
        },
    )

    payload = sync._resolve_work_provider_status(SimpleNamespace(work_provider='youtrack'))  # noqa: SLF001
    assert payload['provider'] == 'youtrack'
    assert payload['requested_provider'] == 'youtrack'
    assert payload['resolution'] == 'explicit'
    assert sync._resolve_work_provider(SimpleNamespace(work_provider='youtrack')) == 'youtrack'  # noqa: SLF001


def test_run_auto_selects_control_plane_and_records_resolution(monkeypatch, tmp_path):
    input_path = tmp_path / 'opportunities.json'
    policy_path = tmp_path / 'policy.json'
    report_path = tmp_path / 'report.json'
    write_json_document_file(input_path, {'opportunities': []}, indent=None, ensure_ascii=True)
    write_json_document_file(policy_path, {}, indent=None, ensure_ascii=True)

    statuses = {
        None: {
            'provider': 'youtrack',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'adapter_only': False,
            'ready': False,
        },
        'control_plane': {
            'provider': 'control_plane',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': [],
            'missing_env': [],
            'adapter_only': True,
            'ready': True,
        },
        'gitlab': {
            'provider': 'gitlab',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': ['DI_EFFECT_GITLAB_TOKEN'],
            'missing_env': ['DI_EFFECT_GITLAB_TOKEN'],
            'adapter_only': True,
            'ready': False,
        },
        'youtrack': {
            'provider': 'youtrack',
            'default_provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'allowed_providers': ['gitlab', 'youtrack', 'control_plane'],
            'required_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
            'adapter_only': False,
            'ready': False,
        },
    }
    seen = {}

    monkeypatch.setattr(sync, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync,
        'resolve_work_provider_status',
        lambda provider=None: dict(statuses[provider]),
    )
    monkeypatch.setattr(
        sync,
        'provider_capabilities',
        lambda provider: _provider_capabilities_for_test(seen, provider),
    )
    monkeypatch.setattr(sync, 'load_work_item_state', lambda **_kwargs: ({}, {}))
    monkeypatch.setattr(
        sync,
        '_build_plan_with_diagnostics',
        lambda **_kwargs: ([], {'considered': 0, 'skipped_total': 0}),
    )

    args = SimpleNamespace(
        opportunities_json='opportunities.json',
        report_json='report.json',
        score_threshold=24,
        reactivate_threshold=36,
        max_actions=1,
        policy_json='policy.json',
        status='next',
        scope='refactor-evolution',
        owner='owner',
        agent='agent',
        work_provider='auto',
        commit_type='refactor',
        apply=False,
        prune_stale=False,
    )
    exit_code = sync._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert seen['provider'] == 'control_plane'
    payload = load_json_mapping_file(report_path)
    assert payload['inputs']['work_provider'] == 'control_plane'
    assert payload['inputs']['work_provider_requested'] == 'auto'
    assert payload['inputs']['work_provider_resolution'] == 'auto_ready'


def _provider_capabilities_for_test(seen, provider):  # noqa: ANN001
    seen['provider'] = provider
    return {
        'provider': provider,
        'state_supported': True,
        'operation_supported': True,
        'supported_state_providers': ['control_plane', 'gitlab', 'youtrack'],
        'supported_operation_providers': ['control_plane', 'gitlab', 'youtrack'],
        'fallback_provider': 'youtrack',
    }

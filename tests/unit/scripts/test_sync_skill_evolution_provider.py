"""Provider-resolution tests for scripts.maintenance.sync_skill_evolution_tasks."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import sync_skill_evolution_tasks as sync
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file

# ============================================================================
# Tests
# ============================================================================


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
    payload = load_json_mapping_file(report_path)
    assert payload['apply'] is False
    assert payload['inputs']['apply_requested'] is True
    assert payload['inputs']['apply_effective'] is False
    assert payload['inputs']['work_provider'] == 'gitlab'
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
    payload = load_json_mapping_file(report_path)
    assert payload['apply'] is False
    assert payload['inputs']['apply_requested'] is True
    assert payload['inputs']['apply_effective'] is False
    assert payload['inputs']['provider_state_metadata']['state_error_category'] == 'missing_env'
    assert 'state bootstrap is unavailable' in str(payload['inputs']['apply_downgrade_reason'])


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
        work_provider='auto',
        commit_type='docs',
        apply=False,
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

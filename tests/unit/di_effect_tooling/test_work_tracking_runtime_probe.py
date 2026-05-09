"""Tests for work-tracking runtime probe helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.work_tracking.runtime.probe as probe_module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_work_provider_runtime_probe_reports_no_local_runtime_requirement() -> None:
    payload = probe_module.resolve_work_provider_runtime_probe(
        'gitlab',
        environ={'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com'},
        timeout_seconds=0.5,
    )

    assert payload['provider'] == 'gitlab'
    assert payload['runtime_check_required'] is False
    assert payload['runtime_checked'] is False
    assert payload['runtime_ready'] is True
    assert payload['runtime_endpoint'] == ''
    assert payload['runtime_port'] == 0
    assert payload['runtime_detail'] == 'provider does not require a local runtime probe'
    assert payload['runtime_auth_check_required'] is False
    assert payload['runtime_auth_checked'] is False


def test_resolve_work_provider_runtime_probe_uses_policy_default_when_provider_missing() -> None:
    payload = probe_module.resolve_work_provider_runtime_probe(timeout_seconds=0.5)

    assert payload['provider'] == 'control_plane'
    assert payload['runtime_ready'] is True
    assert payload['runtime_detail'] == 'provider does not require a local runtime probe'


def test_render_work_provider_runtime_probe_summary_formats_unreachable() -> None:
    summary = probe_module.render_work_provider_runtime_probe_summary(
        {
            'runtime_checked': True,
            'runtime_ready': False,
            'runtime_endpoint': 'https://gitlab.example.com',
            'runtime_detail': 'remote endpoint refused the connection',
        }
    )

    assert 'https://gitlab.example.com' in summary
    assert 'unreachable' in summary


def test_render_work_provider_runtime_probe_summary_formats_not_probed_endpoint() -> None:
    summary = probe_module.render_work_provider_runtime_probe_summary(
        {
            'runtime_checked': False,
            'runtime_ready': True,
            'runtime_endpoint': 'https://gitlab.example.com',
            'runtime_detail': 'provider does not require a local runtime probe',
        }
    )

    assert summary == (
        'https://gitlab.example.com not probed: provider does not require a local runtime probe'
    )


def test_render_work_provider_runtime_probe_summary_without_endpoint_returns_detail() -> None:
    summary = probe_module.render_work_provider_runtime_probe_summary(
        {
            'runtime_checked': False,
            'runtime_ready': True,
            'runtime_endpoint': '',
            'runtime_detail': 'provider does not require a local runtime probe',
        }
    )

    assert summary == 'provider does not require a local runtime probe'

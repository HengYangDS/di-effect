"""Tests for scripts.checks.check_work_tracking_control_plane_lock."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_work_tracking_control_plane_lock as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_with_default_policy():
    issues, statuses = module._collect_issues()  # noqa: SLF001
    assert issues == []
    assert statuses
    assert 'gitlab' in statuses


def test_collect_issues_reports_default_provider_mismatch(monkeypatch):
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_PROVIDER', 'youtrack')
    issues, _statuses = module._collect_issues()  # noqa: SLF001
    assert any('default provider must equal single master provider' in issue for issue in issues)


def test_collect_issues_reports_non_master_without_violation(monkeypatch):
    def _fake_status(provider, **_kwargs):  # noqa: ANN001
        if provider == 'gitlab':
            return {
                'authoritative_provider': True,
                'control_plane_locked': True,
                'adapter_only': False,
                'violations': [],
            }
        return {
            'authoritative_provider': False,
            'control_plane_locked': False,
            'adapter_only': False,
            'violations': [],
        }

    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _fake_status)
    issues, _statuses = module._collect_issues()  # noqa: SLF001
    assert any('non-master provider must emit lock violations' in issue for issue in issues)

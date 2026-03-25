"""Host-resolution portability tests for bootstrap_agentic_team_workspace."""

from scripts.ops import bootstrap_agentic_team_workspace as module


def test_resolve_work_tracking_host_defaults_to_localhost():
    assert module._resolve_work_tracking_host('youtrack', {}) == 'localhost'  # noqa: SLF001


def test_default_work_tracking_host_is_localhost():
    assert module.DEFAULT_WORK_TRACKING_HOST == 'localhost'

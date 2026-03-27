"""Tests for di_effect_tooling.repo.work_tracking_defaults."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.work_tracking_defaults as module
from di_effect_tooling.repo.work_tracking_policy import single_master_provider

# ============================================================================
# Tests
# ============================================================================


def test_default_master_provider_matches_policy_single_master():
    assert module.default_master_provider() == single_master_provider()


def test_default_adapter_provider_prefers_adapter_only_provider(monkeypatch):
    monkeypatch.setattr(module, 'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS', ('gitlab', 'control_plane'))
    monkeypatch.setattr(module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('youtrack', 'gitlab'))

    assert module.default_adapter_provider('youtrack') == 'gitlab'


def test_default_adapter_provider_respects_exclude(monkeypatch):
    monkeypatch.setattr(module, 'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS', ('gitlab', 'control_plane'))
    monkeypatch.setattr(module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('youtrack', 'gitlab'))

    assert (
        module.default_adapter_provider('youtrack', exclude=('gitlab', 'control_plane'))
        == 'youtrack'
    )


def test_default_adapter_provider_falls_back_to_allowed_provider(monkeypatch):
    monkeypatch.setattr(module, 'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS', ('control_plane',))
    monkeypatch.setattr(module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('control_plane', 'jira'))

    assert (
        module.default_adapter_provider('control_plane', exclude=('gitlab', 'youtrack')) == 'jira'
    )


def test_work_tracking_path_defaults_share_common_root():
    root = module.WORK_TRACKING_ARTIFACTS_ROOT + '/'
    assert module.WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON.startswith(root)
    assert module.WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_CUTOVER_JSON.startswith(root)
    assert module.WORK_TRACKING_DUAL_TRACK_RECONCILE_JSON.startswith(root)
    assert module.WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON.startswith(root)
    assert module.WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON.startswith(root)
    assert module.WORK_TRACKING_DUAL_TRACK_RECONCILE_CUTOVER_JSON.startswith(root)
    assert module.WORK_TRACKING_CUTOVER_DRY_RUN_JSON.startswith(root)
    assert module.WORK_TRACKING_CUTOVER_DRY_RUN_CUTOVER_JSON.startswith(root)
    assert module.WORK_TRACKING_STATE_MIRROR_REPORT_JSON.startswith(root)
    assert module.WORK_TRACKING_STATE_MIRROR_CUTOVER_JSON.startswith(root)
    assert module.WORK_TRACKING_YOUTRACK_CHANNEL_POC_JSON.startswith(root)
    assert module.WORK_TRACKING_YOUTRACK_CHANNEL_POC_CUTOVER_JSON.startswith(root)
    assert module.WORK_TRACKING_RECONCILE_DAILY_DIR.startswith(root)
    assert module.WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON.startswith(root)
    assert module.WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON.startswith(root)
    assert module.WORK_TRACKING_STABILITY_WINDOW_CUTOVER_STAGE_JSON.startswith(root)
    assert module.WORK_TRACKING_STABILITY_WINDOW_LATEST_JSON.startswith(root)
    assert module.WORK_TRACKING_STABILITY_WINDOW_LATEST_OPS_CYCLE_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_CUTOVER_STAGE_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_CUTOVER_STAGE_DIR.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_CUTOVER_STAGE_DIR.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_CUTOVER_STAGE_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_OPS_CYCLE_JSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_CUTOVER_STAGE_NDJSON.startswith(root)
    assert module.WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_OPS_CYCLE_NDJSON.startswith(root)
    assert module.WORK_TRACKING_OPS_CYCLE_LATEST_JSON.startswith(root)
    assert module.WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON.startswith(root)
    assert module.WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR.startswith(root)
    assert module.WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON.startswith(root)


def test_work_tracking_provider_acceptance_cutover_json():
    assert (
        module.work_tracking_provider_acceptance_cutover_json('source')
        == 'var/artifacts/work_tracking/provider_acceptance.source.cutover.json'
    )


def test_work_tracking_state_mirror_runtime_json():
    assert (
        module.work_tracking_state_mirror_runtime_json('gitlab', 'plan')
        == 'var/artifacts/work_tracking/state_mirror.gitlab_runtime_plan.json'
    )

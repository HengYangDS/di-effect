"""Shared defaults for work-tracking runtime scripts.

Responsibility: Provide canonical provider/path defaults used by run/check scripts.
Usage: Import constants/helpers instead of repeating hard-coded defaults.
Boundary: Pure value logic; no filesystem, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable

from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import single_master_provider

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'WORK_TRACKING_ARTIFACTS_ROOT',
    'WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_CUTOVER_JSON',
    'WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON',
    'WORK_TRACKING_CUTOVER_DRY_RUN_CUTOVER_JSON',
    'WORK_TRACKING_CUTOVER_DRY_RUN_JSON',
    'WORK_TRACKING_DUAL_TRACK_RECONCILE_CUTOVER_JSON',
    'WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON',
    'WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON',
    'WORK_TRACKING_DUAL_TRACK_RECONCILE_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_CUTOVER_STAGE_DIR',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_CUTOVER_STAGE_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_CUTOVER_STAGE_NDJSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_OPS_CYCLE_NDJSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_DIR',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_NDJSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_CUTOVER_STAGE_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_OPS_CYCLE_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_CUTOVER_STAGE_DIR',
    'WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR',
    'WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR',
    'WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR',
    'WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON',
    'WORK_TRACKING_OPS_CYCLE_INDEX_NDJSON',
    'WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON',
    'WORK_TRACKING_OPS_CYCLE_LATEST_JSON',
    'WORK_TRACKING_RECONCILE_DAILY_DIR',
    'WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON',
    'WORK_TRACKING_STATE_MIRROR_CUTOVER_JSON',
    'WORK_TRACKING_STATE_MIRROR_REPORT_JSON',
    'WORK_TRACKING_STABILITY_WINDOW_CUTOVER_STAGE_JSON',
    'WORK_TRACKING_STABILITY_WINDOW_ARCHIVE_DIR',
    'WORK_TRACKING_STABILITY_WINDOW_INDEX_NDJSON',
    'WORK_TRACKING_STABILITY_WINDOW_LATEST_OPS_CYCLE_JSON',
    'WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON',
    'WORK_TRACKING_STABILITY_WINDOW_LATEST_JSON',
    'WORK_TRACKING_YOUTRACK_CHANNEL_POC_CUTOVER_JSON',
    'WORK_TRACKING_YOUTRACK_CHANNEL_POC_JSON',
    'work_tracking_provider_acceptance_cutover_json',
    'work_tracking_state_mirror_runtime_json',
    'default_adapter_provider',
    'default_master_provider',
]

# ============================================================================
# Types and Constants
# ============================================================================

_FALLBACK_PROVIDER_ORDER = ('gitlab', 'youtrack')

WORK_TRACKING_ARTIFACTS_ROOT = 'var/artifacts/work_tracking'

WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/control_plane_lock_check.json'
)
WORK_TRACKING_DUAL_TRACK_RECONCILE_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/dual_track_reconcile.json'
)
WORK_TRACKING_DUAL_TRACK_RECONCILE_DAILY_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/dual_track_reconcile.daily.json'
)
WORK_TRACKING_CUTOVER_DRY_RUN_JSON = WORK_TRACKING_ARTIFACTS_ROOT + '/cutover_dry_run.json'
WORK_TRACKING_STATE_MIRROR_REPORT_JSON = WORK_TRACKING_ARTIFACTS_ROOT + '/state_mirror_report.json'
WORK_TRACKING_STATE_MIRROR_CUTOVER_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/state_mirror.cutover.json'
)
WORK_TRACKING_YOUTRACK_CHANNEL_POC_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/youtrack_channel_poc.json'
)
WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_CUTOVER_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/control_plane_lock_check.cutover.json'
)
WORK_TRACKING_DUAL_TRACK_RECONCILE_CUTOVER_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/dual_track_reconcile.cutover.json'
)
WORK_TRACKING_CUTOVER_DRY_RUN_CUTOVER_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/cutover_dry_run.cutover.json'
)
WORK_TRACKING_YOUTRACK_CHANNEL_POC_CUTOVER_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/youtrack_channel_poc.cutover.json'
)

WORK_TRACKING_RECONCILE_DAILY_DIR = WORK_TRACKING_ARTIFACTS_ROOT + '/reconcile_daily'
WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON = WORK_TRACKING_RECONCILE_DAILY_DIR + '/index.ndjson'

WORK_TRACKING_STABILITY_WINDOW_LATEST_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/stability_window/latest.json'
)
WORK_TRACKING_STABILITY_WINDOW_ARCHIVE_DIR = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/stability_window/archive'
)
WORK_TRACKING_STABILITY_WINDOW_INDEX_NDJSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/stability_window/index.ndjson'
)
WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/stability_window.policy.json'
)
WORK_TRACKING_STABILITY_WINDOW_CUTOVER_STAGE_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/stability_window.cutover_stage.json'
)
WORK_TRACKING_STABILITY_WINDOW_LATEST_OPS_CYCLE_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/stability_window/latest.ops_cycle.json'
)

WORK_TRACKING_MASTER_SWITCH_DRILL_DIR = WORK_TRACKING_ARTIFACTS_ROOT + '/master_switch_drill'
WORK_TRACKING_MASTER_SWITCH_DRILL_JSON = WORK_TRACKING_ARTIFACTS_ROOT + '/master_switch_drill.json'
WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR = WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/runs'
WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR = WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/archive'
WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_JSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/latest.json'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_NDJSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/index.ndjson'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/master_switch_drill.policy.json'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_CUTOVER_STAGE_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/master_switch_drill.cutover_stage.json'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_CUTOVER_STAGE_DIR = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR + '/cutover_stage'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_CUTOVER_STAGE_DIR = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR + '/cutover_stage'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/latest.policy.json'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_CUTOVER_STAGE_JSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/latest.cutover_stage.json'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_OPS_CYCLE_JSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/latest.ops_cycle.json'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/index.policy.ndjson'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_CUTOVER_STAGE_NDJSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/index.cutover_stage.ndjson'
)
WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_OPS_CYCLE_NDJSON = (
    WORK_TRACKING_MASTER_SWITCH_DRILL_DIR + '/index.ops_cycle.ndjson'
)

WORK_TRACKING_OPS_CYCLE_LATEST_JSON = WORK_TRACKING_ARTIFACTS_ROOT + '/ops_cycle/latest.json'
WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR = WORK_TRACKING_ARTIFACTS_ROOT + '/ops_cycle/archive'
WORK_TRACKING_OPS_CYCLE_INDEX_NDJSON = WORK_TRACKING_ARTIFACTS_ROOT + '/ops_cycle/index.ndjson'
WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/ops_cycle/latest.policy.json'
)
WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR = WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR + '/policy'
WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/ops_cycle/index.policy.ndjson'
)
WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON = (
    WORK_TRACKING_ARTIFACTS_ROOT + '/dual_track_reconcile.policy.json'
)

# ============================================================================
# Public API
# ============================================================================


def default_master_provider() -> str:
    """Return canonical default source provider for single-master workflows.

    Returns:
        str: Canonical single-master provider token.
    """
    return str(single_master_provider() or '').strip().lower()


def default_adapter_provider(source_provider: str = '', *, exclude: Iterable[str] = ()) -> str:
    """Return preferred adapter-side provider for mirror/reconcile workflows.

    Args:
        source_provider (str): Source-side provider to exclude from adapter selection.
        exclude (Iterable[str]): Additional provider tokens to exclude.

    Returns:
        str: Selected adapter-side provider token.

    Resolution order:
    1. First adapter-only provider not excluded.
    2. Fallback order (`gitlab`, then `youtrack`) not excluded.
    3. First allowed provider not excluded.
    4. Source provider or fallback primary provider.
    """
    source = str(source_provider or '').strip().lower() or default_master_provider()
    excluded = {source, 'control_plane'}
    for item in exclude:
        token = str(item or '').strip().lower()
        if token:
            excluded.add(token)

    for item in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS:
        token = str(item or '').strip().lower()
        if token and token not in excluded:
            return token

    for token in _FALLBACK_PROVIDER_ORDER:
        if token not in excluded:
            return token

    for item in WORK_TRACKING_ALLOWED_PROVIDERS:
        token = str(item or '').strip().lower()
        if token and token not in excluded:
            return token

    return source or _FALLBACK_PROVIDER_ORDER[0]


def work_tracking_provider_acceptance_cutover_json(role: str) -> str:
    """Return provider-acceptance cutover report path for a role token.

    Args:
        role (str): Provider role token.

    Returns:
        str: Provider-acceptance cutover artifact path.
    """
    token = str(role or '').strip().lower() or 'unknown'
    return WORK_TRACKING_ARTIFACTS_ROOT + '/provider_acceptance.{0}.cutover.json'.format(token)


def work_tracking_state_mirror_runtime_json(provider: str, report_suffix: str) -> str:
    """Return runtime state-mirror report path for provider/suffix.

    Args:
        provider (str): Provider token embedded in the artifact name.
        report_suffix (str): Runtime report suffix token.

    Returns:
        str: Runtime state-mirror artifact path.
    """
    provider_token = str(provider or '').strip().lower() or 'unknown'
    suffix = str(report_suffix or '').strip().lower() or 'unknown'
    return WORK_TRACKING_ARTIFACTS_ROOT + '/state_mirror.{0}_runtime_{1}.json'.format(
        provider_token,
        suffix,
    )

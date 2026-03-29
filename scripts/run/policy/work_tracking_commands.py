"""Work-tracking command builders for policy step assembly."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Dict
from typing import List

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_cli_args
from scripts.run.policy import constants as policy_constants

# ============================================================================
# Helpers
# ============================================================================

_POLICY_WORK_TRACKING_RECONCILE_EXIT_ON_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_RECONCILE_EXIT_ON_DRIFT_ENV
)
_POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV
)
_POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV = (
    policy_constants.POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV
)
_POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV
)
_POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV
)
_POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV
)
_POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV
)
_POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV
)
_POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV
)
_POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV
)


def _env_int(name: str, *, default: int, minimum: int = 0, env_get=get_env) -> int:
    """Parse one integer environment value with fallback and lower bound.

    Args:
        name (str): Environment variable name.
        default (int): Fallback value when parse fails.
        minimum (int): Minimum returned value.
        env_get: Environment lookup function used for override-aware reads.

    Returns:
        int: Normalized integer value.
    """
    raw = str(env_get(name, default=str(default)) or '').strip()
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= int(minimum) else int(minimum)


def _build_work_tracking_commands(
    *,
    work_tracking_lock_strict_readiness: bool,
    env_get=None,
    env_get_bool_fn=None,
) -> Dict[str, List[str]]:
    """Build work-tracking policy commands from environment-backed defaults."""
    env_get = get_env if env_get is None else env_get
    env_get_bool_fn = get_env_bool if env_get_bool_fn is None else env_get_bool_fn
    work_tracking_control_plane_lock_command = [
        sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
    ]
    if work_tracking_lock_strict_readiness:
        work_tracking_control_plane_lock_command.append('--strict-readiness')
    work_tracking_default_source = default_master_provider()
    work_tracking_default_target = default_adapter_provider(work_tracking_default_source)
    work_tracking_reconcile_source = str(
        env_get(
            _POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV,
            default=work_tracking_default_source,
        )
        or work_tracking_default_source
    )
    work_tracking_reconcile_target = str(
        env_get(
            _POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV,
            default=work_tracking_default_target,
        )
        or work_tracking_default_target
    )
    work_tracking_reconcile_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_dual_track_reconcile',
        '--source-provider',
        work_tracking_reconcile_source,
        '--target-provider',
        work_tracking_reconcile_target,
        '--output-json',
        WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON,
    ]
    if env_get_bool_fn(_POLICY_WORK_TRACKING_RECONCILE_EXIT_ON_DRIFT_ENV, default=True):
        work_tracking_reconcile_command.append('--exit-on-drift')
    work_tracking_stability_required_runs = _env_int(
        _POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV,
        default=5,
        minimum=1,
        env_get=env_get,
    )
    work_tracking_stability_max_allowed_drift = _env_int(
        _POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV,
        default=0,
        minimum=0,
        env_get=env_get,
    )
    work_tracking_stability_daily_index = str(
        env_get(
            _POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV,
            default=WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON,
        )
        or WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
    )
    work_tracking_stability_output_json = str(
        env_get(
            _POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON,
        )
        or WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON
    )
    work_tracking_stability_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_stability_window',
        '--source-provider',
        work_tracking_reconcile_source,
        '--target-provider',
        work_tracking_reconcile_target,
        '--required-runs',
        str(work_tracking_stability_required_runs),
        '--max-allowed-drift',
        str(work_tracking_stability_max_allowed_drift),
        '--daily-index-file',
        work_tracking_stability_daily_index,
        '--output-json',
        work_tracking_stability_output_json,
    ]
    if env_get_bool_fn(_POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV, default=True):
        work_tracking_stability_command.append('--require-ok-status')
    else:
        work_tracking_stability_command.append('--allow-non-ok-status')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV, default=False):
        work_tracking_stability_command.append('--run-daily-reconcile')
    else:
        work_tracking_stability_command.append('--skip-daily-reconcile')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV, default=False):
        work_tracking_stability_command.append('--daily-exit-on-drift')
    else:
        work_tracking_stability_command.append('--daily-allow-drift')
    work_tracking_master_switch_primary = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV,
            default=work_tracking_reconcile_source,
        )
        or work_tracking_reconcile_source
    )
    work_tracking_master_switch_secondary = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV,
            default=work_tracking_reconcile_target,
        )
        or work_tracking_reconcile_target
    )
    work_tracking_master_switch_env_file = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV,
            default='',
        )
        or ''
    ).strip()
    work_tracking_master_switch_no_env_file = env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV,
        default=False,
    )
    work_tracking_master_switch_use_mcp_auth_fallback = env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV,
        default=True,
    )
    work_tracking_master_switch_output_json = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON
    )
    work_tracking_master_switch_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        work_tracking_master_switch_primary,
        '--secondary-provider',
        work_tracking_master_switch_secondary,
        *build_work_tracking_env_cli_args(
            env_file=work_tracking_master_switch_env_file,
            no_env_file=work_tracking_master_switch_no_env_file,
            use_mcp_auth_token_fallback=work_tracking_master_switch_use_mcp_auth_fallback,
        ),
        '--output-json',
        work_tracking_master_switch_output_json,
    ]
    if env_get_bool_fn(_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV, default=True):
        work_tracking_master_switch_command.append('--require-ready')
    else:
        work_tracking_master_switch_command.append('--allow-unready')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV, default=False):
        work_tracking_master_switch_command.append('--allow-drift')
    else:
        work_tracking_master_switch_command.append('--exit-on-drift')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV, default=True):
        work_tracking_master_switch_command.append('--continue-on-failure')
    else:
        work_tracking_master_switch_command.append('--fail-fast')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV, default=False):
        work_tracking_master_switch_command.append('--run-cutover-dry-run')
    else:
        work_tracking_master_switch_command.append('--skip-cutover-dry-run')
    work_tracking_snapshot_primary = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV,
            default=work_tracking_master_switch_primary,
        )
        or work_tracking_master_switch_primary
    )
    work_tracking_snapshot_secondary = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV,
            default=work_tracking_master_switch_secondary,
        )
        or work_tracking_master_switch_secondary
    )
    work_tracking_snapshot_env_file = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV,
            default=work_tracking_master_switch_env_file,
        )
        or work_tracking_master_switch_env_file
    ).strip()
    work_tracking_snapshot_no_env_file = env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV,
        default=False,
    )
    work_tracking_snapshot_use_mcp_auth_fallback = env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV,
        default=True,
    )
    work_tracking_snapshot_run_id = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV,
            default='',
        )
        or ''
    ).strip()
    work_tracking_snapshot_artifact_root = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
    )
    work_tracking_snapshot_archive_dir = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR
    )
    work_tracking_snapshot_latest_output_json = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON
    )
    work_tracking_snapshot_index_file = str(
        env_get(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON
    )
    work_tracking_master_switch_snapshot_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_snapshot',
        '--primary-provider',
        work_tracking_snapshot_primary,
        '--secondary-provider',
        work_tracking_snapshot_secondary,
        *build_work_tracking_env_cli_args(
            env_file=work_tracking_snapshot_env_file,
            no_env_file=work_tracking_snapshot_no_env_file,
            use_mcp_auth_token_fallback=work_tracking_snapshot_use_mcp_auth_fallback,
        ),
        '--artifact-root',
        work_tracking_snapshot_artifact_root,
        '--archive-dir',
        work_tracking_snapshot_archive_dir,
        '--latest-output-json',
        work_tracking_snapshot_latest_output_json,
        '--index-file',
        work_tracking_snapshot_index_file,
    ]
    if work_tracking_snapshot_run_id:
        work_tracking_master_switch_snapshot_command.extend(
            ['--run-id', work_tracking_snapshot_run_id]
        )
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV, default=True
    ):
        work_tracking_master_switch_snapshot_command.append('--require-ready')
    else:
        work_tracking_master_switch_snapshot_command.append('--allow-unready')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV, default=False):
        work_tracking_master_switch_snapshot_command.append('--allow-drift')
    else:
        work_tracking_master_switch_snapshot_command.append('--exit-on-drift')
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV,
        default=True,
    ):
        work_tracking_master_switch_snapshot_command.append('--continue-on-failure')
    else:
        work_tracking_master_switch_snapshot_command.append('--fail-fast')
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV,
        default=False,
    ):
        work_tracking_master_switch_snapshot_command.append('--run-cutover-dry-run')
    else:
        work_tracking_master_switch_snapshot_command.append('--skip-cutover-dry-run')
    work_tracking_ops_cycle_source = str(
        env_get(
            _POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV,
            default=work_tracking_reconcile_source,
        )
        or work_tracking_reconcile_source
    )
    work_tracking_ops_cycle_target = str(
        env_get(
            _POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV,
            default=work_tracking_reconcile_target,
        )
        or work_tracking_reconcile_target
    )
    work_tracking_ops_cycle_env_file = str(
        env_get(
            _POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV,
            default='',
        )
        or ''
    ).strip()
    work_tracking_ops_cycle_no_env_file = env_get_bool_fn(
        _POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV,
        default=False,
    )
    work_tracking_ops_cycle_use_mcp_auth_fallback = env_get_bool_fn(
        _POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV,
        default=True,
    )
    work_tracking_ops_cycle_output_json = str(
        env_get(
            _POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON,
        )
        or WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON
    )
    work_tracking_ops_cycle_archive_dir = str(
        env_get(
            _POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV,
            default=WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR,
        )
        or WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR
    )
    work_tracking_ops_cycle_index_file = str(
        env_get(
            _POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV,
            default=WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON,
        )
        or WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON
    )
    work_tracking_ops_cycle_stability_required_runs = _env_int(
        _POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV,
        default=5,
        minimum=1,
        env_get=env_get,
    )
    work_tracking_ops_cycle_stability_max_allowed_drift = _env_int(
        _POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV,
        default=0,
        minimum=0,
        env_get=env_get,
    )
    work_tracking_ops_cycle_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_ops_cycle',
        '--source-provider',
        work_tracking_ops_cycle_source,
        '--target-provider',
        work_tracking_ops_cycle_target,
        '--stability-required-runs',
        str(work_tracking_ops_cycle_stability_required_runs),
        '--stability-max-allowed-drift',
        str(work_tracking_ops_cycle_stability_max_allowed_drift),
        *build_work_tracking_env_cli_args(
            env_file=work_tracking_ops_cycle_env_file,
            no_env_file=work_tracking_ops_cycle_no_env_file,
            use_mcp_auth_token_fallback=work_tracking_ops_cycle_use_mcp_auth_fallback,
        ),
        '--output-json',
        work_tracking_ops_cycle_output_json,
        '--archive-dir',
        work_tracking_ops_cycle_archive_dir,
        '--index-file',
        work_tracking_ops_cycle_index_file,
    ]
    if env_get_bool_fn(_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV, default=True):
        work_tracking_ops_cycle_command.append('--run-daily-reconcile')
    else:
        work_tracking_ops_cycle_command.append('--skip-daily-reconcile')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV, default=True):
        work_tracking_ops_cycle_command.append('--run-stability-window')
    else:
        work_tracking_ops_cycle_command.append('--skip-stability-window')
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV, default=False
    ):
        work_tracking_ops_cycle_command.append('--run-master-switch-snapshot')
    else:
        work_tracking_ops_cycle_command.append('--skip-master-switch-snapshot')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV, default=False):
        work_tracking_ops_cycle_command.append('--daily-exit-on-drift')
    else:
        work_tracking_ops_cycle_command.append('--daily-allow-drift')
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV, default=True
    ):
        work_tracking_ops_cycle_command.append('--stability-require-ok-status')
    else:
        work_tracking_ops_cycle_command.append('--stability-allow-non-ok-status')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV, default=True):
        work_tracking_ops_cycle_command.append('--snapshot-require-ready')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-allow-unready')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV, default=True):
        work_tracking_ops_cycle_command.append('--snapshot-allow-drift')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-exit-on-drift')
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV, default=True
    ):
        work_tracking_ops_cycle_command.append('--snapshot-continue-on-failure')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-fail-fast')
    if env_get_bool_fn(
        _POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV,
        default=False,
    ):
        work_tracking_ops_cycle_command.append('--snapshot-run-cutover-dry-run')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-skip-cutover-dry-run')
    if env_get_bool_fn(_POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV, default=True):
        work_tracking_ops_cycle_command.append('--continue-on-failure')
    else:
        work_tracking_ops_cycle_command.append('--fail-fast')
    return {
        'work_tracking_control_plane_lock_command': work_tracking_control_plane_lock_command,
        'work_tracking_reconcile_command': work_tracking_reconcile_command,
        'work_tracking_stability_command': work_tracking_stability_command,
        'work_tracking_master_switch_command': work_tracking_master_switch_command,
        'work_tracking_master_switch_snapshot_command': work_tracking_master_switch_snapshot_command,
        'work_tracking_ops_cycle_command': work_tracking_ops_cycle_command,
    }

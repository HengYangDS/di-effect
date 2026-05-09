"""Tests for daily snapshot step planning."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.workflow.execution.snapshots.daily.planning as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from tests._factories import default_args

# ============================================================================
# Test Data
# ============================================================================

_DAILY_PLANNING_ARG_DEFAULTS = {
    'skip_policy': True,
    'include_work_tracking_sync': False,
    'work_tracking_source_provider': '',
    'work_tracking_target_provider': '',
    'skip_golden_path': True,
    'include_examples': False,
    'include_e2e': False,
    'env_file': '',
    'artifacts_dir': 'var/artifacts/golden_path',
}

# ============================================================================
# Tests
# ============================================================================


def test_build_snapshot_steps_includes_work_tracking_command_with_expected_flags() -> None:
    steps = module.build_snapshot_steps(
        default_args(
            _DAILY_PLANNING_ARG_DEFAULTS,
            include_work_tracking_sync=True,
            work_tracking_source_provider='control_plane',
            work_tracking_target_provider='gitlab',
            env_file='.config/env/tools/.env.tools.local',
        ),
        snapshot_id='snap_001',
    )

    assert [step.name for step in steps] == [
        'work_tracking_reconcile',
        'work_tracking_projection_plan',
    ]
    assert [step.evidence_suffix for step in steps] == [
        'work-tracking-reconcile',
        'work-tracking-projection',
    ]
    assert all(step.include_evidence_dir is False for step in steps)
    assert list(steps[0].command) == build_required_command_plane_tool_command(
        'repo.workflow.reconcile',
        '--source-provider',
        'control_plane',
        '--target-provider',
        'gitlab',
        '--allow-drift',
        '--output-json',
        'var/artifacts/work_tracking/daily/snap_001_reconcile.json',
        '--env-file',
        '.config/env/tools/.env.tools.local',
    )
    assert list(steps[1].command) == build_required_command_plane_tool_command(
        'repo.workflow.projection',
        '--source-provider',
        'control_plane',
        '--target-provider',
        'gitlab',
        '--dry-run',
        '--responsible-agent-id',
        'daily-snapshot',
        '--output-json',
        'var/artifacts/work_tracking/daily/snap_001_projection.json',
        '--env-file',
        '.config/env/tools/.env.tools.local',
    )


def test_build_snapshot_steps_skips_disabled_work_tracking_step() -> None:
    steps = module.build_snapshot_steps(
        default_args(_DAILY_PLANNING_ARG_DEFAULTS, include_work_tracking_sync=False),
        snapshot_id='snap_002',
    )

    assert steps == []


def test_build_snapshot_steps_uses_canonical_policy_entrypoint() -> None:
    steps = module.build_snapshot_steps(
        default_args(_DAILY_PLANNING_ARG_DEFAULTS, skip_policy=False),
        snapshot_id='snap_policy',
    )

    assert len(steps) == 1
    assert steps[0].name == 'policy_gates'
    assert steps[0].command == tuple(module.shared_command_kernel.build_policy_cli_command())


def test_build_snapshot_steps_uses_runtime_delivery_entrypoints() -> None:
    steps = module.build_snapshot_steps(
        default_args(
            _DAILY_PLANNING_ARG_DEFAULTS,
            skip_golden_path=False,
            include_examples=True,
            include_e2e=True,
            env_file='.config/env/integration/.env.local',
        ),
        snapshot_id='snap_003',
    )

    assert [step.name for step in steps] == [
        'data_platform_golden_path',
        'data_platform_examples',
    ]
    assert steps[0].command == tuple(
        build_required_command_plane_tool_command(
            'repo.workflow.data-platform.golden-path',
            '--artifacts-dir',
            'var/artifacts/golden_path',
            '--run-id',
            'snap_003',
        )
    )
    assert steps[1].command == tuple(
        build_required_command_plane_tool_command(
            'repo.workflow.data-platform.examples',
            '--include-e2e',
            '--env-file',
            '.config/env/integration/.env.local',
        )
    )

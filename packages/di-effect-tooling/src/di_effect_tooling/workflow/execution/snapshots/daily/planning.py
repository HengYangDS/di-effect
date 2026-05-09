"""Daily snapshot step planning.

Responsibility: compile daily snapshot command steps from normalized CLI options.
Usage: import from daily snapshot control and focused planning tests.
Boundary: command planning only; no subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

import di_effect_tooling.repo.runtime.commands.execution.builders as shared_command_kernel
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class DailySnapshotStep:
    """One planned daily snapshot command step."""

    name: str
    command: Tuple[str, ...]
    evidence_suffix: str
    include_evidence_dir: bool = True


def build_snapshot_steps(args: object, *, snapshot_id: str) -> list:
    """Build daily snapshot steps from parsed arguments."""
    steps = []
    if not bool(getattr(args, 'skip_policy', False)):
        steps.append(
            DailySnapshotStep(
                name='policy_gates',
                command=tuple(shared_command_kernel.build_policy_cli_command()),
                evidence_suffix='policy',
            )
        )
    if bool(getattr(args, 'include_work_tracking_sync', False)):
        source_provider = str(getattr(args, 'work_tracking_source_provider', '') or '').strip()
        target_provider = str(getattr(args, 'work_tracking_target_provider', '') or '').strip()
        env_file = str(getattr(args, 'env_file', '') or '').strip()
        provider_args = _work_tracking_provider_args(source_provider, target_provider)
        env_args = ['--env-file', env_file] if env_file else []
        steps.extend(
            [
                DailySnapshotStep(
                    name='work_tracking_reconcile',
                    command=tuple(
                        build_required_command_plane_tool_command(
                            'repo.workflow.reconcile',
                            *provider_args,
                            '--allow-drift',
                            '--output-json',
                            f'var/artifacts/work_tracking/daily/{snapshot_id}_reconcile.json',
                            *env_args,
                        )
                    ),
                    evidence_suffix='work-tracking-reconcile',
                    include_evidence_dir=False,
                ),
                DailySnapshotStep(
                    name='work_tracking_projection_plan',
                    command=tuple(
                        build_required_command_plane_tool_command(
                            'repo.workflow.projection',
                            *provider_args,
                            '--dry-run',
                            '--responsible-agent-id',
                            'daily-snapshot',
                            '--output-json',
                            f'var/artifacts/work_tracking/daily/{snapshot_id}_projection.json',
                            *env_args,
                        )
                    ),
                    evidence_suffix='work-tracking-projection',
                    include_evidence_dir=False,
                ),
            ]
        )
    if not bool(getattr(args, 'skip_golden_path', False)):
        steps.append(
            DailySnapshotStep(
                name='data_platform_golden_path',
                command=tuple(
                    build_required_command_plane_tool_command(
                        'repo.workflow.data-platform.golden-path',
                        '--artifacts-dir',
                        str(getattr(args, 'artifacts_dir', '') or 'var/artifacts/golden_path'),
                        '--run-id',
                        snapshot_id,
                    )
                ),
                evidence_suffix='golden-path',
            )
        )
    if bool(getattr(args, 'include_examples', False)):
        example_args = []
        if bool(getattr(args, 'include_e2e', False)):
            example_args.append('--include-e2e')
        env_file = str(getattr(args, 'env_file', '') or '').strip()
        if env_file:
            example_args.extend(['--env-file', env_file])
        steps.append(
            DailySnapshotStep(
                name='data_platform_examples',
                command=tuple(
                    build_required_command_plane_tool_command(
                        'repo.workflow.data-platform.examples',
                        *example_args,
                    )
                ),
                evidence_suffix='examples',
            )
        )
    return steps


# ============================================================================
# Private Helpers
# ============================================================================


def _work_tracking_provider_args(source_provider: str, target_provider: str) -> list:
    args = []
    if source_provider:
        args.extend(['--source-provider', source_provider])
    if target_provider:
        args.extend(['--target-provider', target_provider])
    return args

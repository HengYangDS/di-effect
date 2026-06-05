"""Full autonomy rollout command-row projection.

Responsibility: assemble full-rollout rows from shared and profile-specific stage declarations.
Usage: call build_full_stage_commands from the full rollout command surface.
Boundary: command-row construction only; no subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

import di_effect_tooling.repo.autonomy.rollout.assembly.full.context as context
from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.autonomy.rollout.assembly.full.kinds.projection import (
    build_autonomy_service_exec_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Public API
# ============================================================================


def build_ci_emulator_command(**kwargs: object) -> list[str]:
    """Build the CI emulator command for full rollout."""
    mode = str(kwargs.get('ci_emulators_mode') or 'check')
    return build_required_command_plane_tool_command('ci.emulation', '--mode', mode)


def build_runtime_tox_command() -> list[str]:
    """Build the runtime tox matrix command."""
    return build_required_command_plane_tool_command('test.tox-matrix')


def build_learning_tune_command(**kwargs: object) -> list[str]:
    """Build the learning tune command."""
    _ = kwargs
    return build_required_command_plane_tool_command('repo.opportunity.learning-tune')


def build_shared_stage_commands(**kwargs: object) -> list[dict[str, object]]:
    """Build shared full-rollout stage rows."""
    _ = kwargs
    return [
        build_command_row(
            build_required_command_plane_tool_command('env.doctor'),
            stage='baseline',
            label='docker runtime doctor',
        ),
        build_command_row(
            build_required_command_plane_tool_command('ci.gitlab-local', '--check-image'),
            stage='runtime_matrix',
            label='verify gitlab-ci-local helper image availability',
        ),
        build_command_row(
            build_required_command_plane_tool_command('ci.emulation', '--mode', 'check'),
            stage='runtime_matrix',
            label='run CI emulators gate',
        ),
    ]


def build_full_stage_commands(
    *,
    profile: str,
    ci_emulators_mode: str,
    invocation_trigger: str,
    invocation_reason: str,
    runtime_matrix_retry_policy: Mapping[str, object],
) -> list[dict[str, object]]:
    """Build full autonomy rollout command rows for one profile."""
    profile_name = str(profile or 'full').strip() or 'full'
    shared_rows = build_shared_stage_commands(
        profile=profile_name,
        retry_policy=runtime_matrix_retry_policy,
    )
    if profile_name == 'smoke':
        return _smoke_rows(shared_rows)
    return _full_rows(
        shared_rows,
        profile=profile_name,
        ci_emulators_mode=ci_emulators_mode,
        invocation_trigger=invocation_trigger,
        invocation_reason=invocation_reason,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _smoke_rows(shared_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    allowed_labels = {
        'docker runtime doctor',
        'verify gitlab-ci-local helper image availability',
        'run CI emulators gate',
    }
    rows = [_with_smoke(row) for row in shared_rows if row.get('label') in allowed_labels]
    rows.extend(
        _with_smoke(row)
        for row in [
            build_command_row(
                build_required_command_plane_tool_command('repo.check.quality.format-selection'),
                stage='policy',
                label='format selection policy check',
            ),
            build_command_row(
                build_required_command_plane_tool_command(
                    'repo.check.portability.cross-platform',
                    '--changed-only',
                ),
                stage='policy',
                label='cross-platform portability fast gate',
            ),
            build_command_row(
                build_required_command_plane_tool_command(
                    'repo.autonomy.acceptance.problem-triggered',
                    '--trigger',
                    'code_change',
                ),
                stage='validation',
                label='problem-triggered acceptance gate',
            ),
            build_command_row(
                build_required_command_plane_tool_command('repo.autonomy.lifecycle-audit'),
                stage='governance',
                label='autonomy lifecycle audit gate',
            ),
            build_command_row(
                build_required_command_plane_tool_command('repo.cleanup.artifacts'),
                stage='cleanup',
                label='cleanup disposable artifacts',
            ),
            build_command_row(
                build_required_command_plane_tool_command('policy.run', '--mode', 'full'),
                stage='final',
                label='final policy gate',
            ),
        ]
    )
    return rows


def _full_rows(
    shared_rows: list[dict[str, object]],
    *,
    profile: str,
    ci_emulators_mode: str,
    invocation_trigger: str,
    invocation_reason: str,
) -> list[dict[str, object]]:
    rows = list(shared_rows)
    rows.append(
        build_command_row(
            [
                *build_ci_emulator_command(
                    ci_emulators_mode=ci_emulators_mode,
                    allow_both=ci_emulators_mode == 'both',
                ),
                '--mode',
                profile,
                '--auto-scan-refactor-opportunities',
            ],
            stage='runtime_matrix',
            label='ci pipeline parity lane',
        )
    )
    rows.append(
        build_command_row(
            build_required_command_plane_tool_command('repo.opportunity.refactor-scan'),
            stage='learning',
            label='scan refactor opportunities',
            required=False,
        )
    )
    rows.append(
        build_command_row(
            build_autonomy_service_exec_command(
                service_name='autonomy',
                inner_command=_learning_memory_inner_command(
                    invocation_trigger=invocation_trigger,
                    invocation_reason=invocation_reason,
                ),
            ),
            stage='learning',
            label='maintain autonomy memory',
        )
    )
    rows.append(
        build_command_row(
            build_required_command_plane_tool_command(
                'repo.autonomy.acceptance.problem-triggered',
                '--trigger',
                'code_change',
            ),
            stage='validation',
            label='problem-triggered acceptance gate',
        )
    )
    rows.append(
        build_command_row(
            build_required_command_plane_tool_command(
                'repo.check.portability.cross-platform',
                '--changed-only',
            ),
            stage='policy',
            label='cross-platform portability fast gate',
        )
    )
    rows.append(
        build_command_row(
            build_runtime_tox_command(),
            stage='runtime_matrix',
            label='runtime tox matrix',
        )
    )
    image = context.autonomy_gate_image()
    rows.append(
        build_command_row(
            ['docker', 'pull', image],
            stage='runtime_matrix',
            label='autonomy helper image availability',
            required=False,
        )
    )
    return rows


def _with_smoke(row: dict[str, object]) -> dict[str, object]:
    updated = dict(row)
    updated['smoke'] = True
    return updated


def _learning_memory_inner_command(
    *,
    invocation_trigger: str,
    invocation_reason: str,
) -> list[str]:
    return list(
        build_learning_tune_command(
            invocation_trigger=invocation_trigger,
            invocation_reason=invocation_reason,
        )
    )

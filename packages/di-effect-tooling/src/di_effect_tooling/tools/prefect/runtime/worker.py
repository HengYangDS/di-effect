"""Prefect worker container runtime command.

Responsibility: own the local Prefect process-worker startup sequence behind ``di-effect``.
Usage: invoke through ``di-effect tools prefect worker`` from the Prefect compose service.
Boundary: Prefect worker lifecycle only; stack lifecycle remains under ``di-effect tools stacks``.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.tools.runtime.container.plan import CommandStep
from di_effect_tooling.tools.runtime.container.plan import ContainerRuntimePlan
from di_effect_tooling.tools.runtime.container.plan import container_plan_main

# ============================================================================
# Types and Constants
# ============================================================================

_PLAN = ContainerRuntimePlan(
    summary='Create the configured process work pool and run the local Prefect worker.',
    required_env=(
        'PREFECT_WORKER_DELAY',
        'PREFECT_WORK_POOL_NAME',
        'PREFECT_BOOTSTRAP_PACKAGES',
    ),
    bootstrap_packages_env='PREFECT_BOOTSTRAP_PACKAGES',
    initial_delay_env='PREFECT_WORKER_DELAY',
    before=(
        CommandStep(
            ('prefect', 'work-pool', 'create', '--type', 'process', '{PREFECT_WORK_POOL_NAME}'),
            tolerate_failure=True,
        ),
    ),
    final=CommandStep(('prefect', 'worker', 'start', '-p', '{PREFECT_WORK_POOL_NAME}')),
)

# ============================================================================
# Main
# ============================================================================

main = container_plan_main(
    _PLAN, command_name=build_command_plane_tool_text('tools.prefect.worker')
)

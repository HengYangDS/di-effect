"""Prefect server container runtime command.

Responsibility: own the local Prefect server startup sequence behind ``di-effect``.
Usage: invoke through ``di-effect tools prefect server`` from the Prefect compose service.
Boundary: Prefect server lifecycle only; stack lifecycle remains under ``di-effect tools stacks``.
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
    summary='Run the local Prefect server.',
    required_env=(
        'PREFECT_SERVER_HOST',
        'PREFECT_SERVER_PORT',
        'PREFECT_BOOTSTRAP_PACKAGES',
    ),
    bootstrap_packages_env='PREFECT_BOOTSTRAP_PACKAGES',
    final=CommandStep(
        (
            'prefect',
            'server',
            'start',
            '--host',
            '{PREFECT_SERVER_HOST}',
            '--port',
            '{PREFECT_SERVER_PORT}',
        )
    ),
)

# ============================================================================
# Main
# ============================================================================

main = container_plan_main(
    _PLAN, command_name=build_command_plane_tool_text('tools.prefect.server')
)

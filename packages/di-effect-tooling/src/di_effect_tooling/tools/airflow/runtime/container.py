"""Airflow container runtime command.

Responsibility: own the Airflow local-stack container startup sequence behind ``di-effect``.
Usage: invoke through ``di-effect tools airflow run`` from the Airflow compose service.
Boundary: Airflow provider lifecycle only; stack lifecycle remains under ``di-effect tools stacks``.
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
    summary='Run the local Airflow scheduler, DAG processor, and API server.',
    required_env=(
        'AIRFLOW_ADMIN_USER',
        'AIRFLOW_ADMIN_PASSWORD',
        'AIRFLOW_ADMIN_EMAIL',
        'AIRFLOW_ADMIN_FIRSTNAME',
        'AIRFLOW_ADMIN_LASTNAME',
        'AIRFLOW_BOOTSTRAP_PACKAGES',
    ),
    bootstrap_packages_env='AIRFLOW_BOOTSTRAP_PACKAGES',
    before=(
        CommandStep(('airflow', 'db', 'migrate')),
        CommandStep(
            (
                'airflow',
                'users',
                'create',
                '--username',
                '{AIRFLOW_ADMIN_USER}',
                '--password',
                '{AIRFLOW_ADMIN_PASSWORD}',
                '--firstname',
                '{AIRFLOW_ADMIN_FIRSTNAME}',
                '--lastname',
                '{AIRFLOW_ADMIN_LASTNAME}',
                '--role',
                'Admin',
                '--email',
                '{AIRFLOW_ADMIN_EMAIL}',
            ),
            tolerate_failure=True,
        ),
    ),
    background=(
        CommandStep(('airflow', 'scheduler')),
        CommandStep(('airflow', 'dag-processor')),
    ),
    final=CommandStep(('airflow', 'api-server')),
)

# ============================================================================
# Main
# ============================================================================

main = container_plan_main(_PLAN, command_name=build_command_plane_tool_text('tools.airflow.run'))

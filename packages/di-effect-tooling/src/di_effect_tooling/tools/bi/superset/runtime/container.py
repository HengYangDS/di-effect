"""Superset container runtime command.

Responsibility: own the local Superset bootstrap and server sequence behind ``di-effect``.
Usage: invoke through ``di-effect tools bi superset run`` from the Superset compose service.
Boundary: Superset provider lifecycle only; stack lifecycle remains under ``di-effect tools stacks``.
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
    summary='Upgrade Superset metadata, ensure the admin user, initialize, and run the server.',
    required_env=(
        'SUPERSET_ADMIN_USER',
        'SUPERSET_ADMIN_PASSWORD',
        'SUPERSET_ADMIN_EMAIL',
        'SUPERSET_ADMIN_FIRSTNAME',
        'SUPERSET_ADMIN_LASTNAME',
        'SUPERSET_RUN_HOST',
        'SUPERSET_RUN_PORT',
    ),
    before=(
        CommandStep(('superset', 'db', 'upgrade')),
        CommandStep(
            (
                'superset',
                'fab',
                'create-admin',
                '--username',
                '{SUPERSET_ADMIN_USER}',
                '--firstname',
                '{SUPERSET_ADMIN_FIRSTNAME}',
                '--lastname',
                '{SUPERSET_ADMIN_LASTNAME}',
                '--email',
                '{SUPERSET_ADMIN_EMAIL}',
                '--password',
                '{SUPERSET_ADMIN_PASSWORD}',
            ),
            tolerate_failure=True,
        ),
        CommandStep(('superset', 'init')),
    ),
    final=CommandStep(
        ('superset', 'run', '-h', '{SUPERSET_RUN_HOST}', '-p', '{SUPERSET_RUN_PORT}')
    ),
)

# ============================================================================
# Main
# ============================================================================

main = container_plan_main(
    _PLAN,
    command_name=build_command_plane_tool_text('tools.bi.superset.run'),
)

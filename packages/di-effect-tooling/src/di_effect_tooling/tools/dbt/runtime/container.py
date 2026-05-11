"""dbt container runtime command.

Responsibility: own the local dbt seed/run/docs sequence behind ``di-effect``.
Usage: invoke through ``di-effect tools dbt run`` from the dbt compose service.
Boundary: dbt provider lifecycle only; stack lifecycle remains under ``di-effect tools stacks``.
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
    summary='Run dbt seed, model execution, docs generation, and docs serving.',
    required_env=('DBT_DOCS_HOST', 'DBT_DOCS_PORT', 'DBT_BOOTSTRAP_PACKAGES'),
    bootstrap_packages_env='DBT_BOOTSTRAP_PACKAGES',
    before=(
        CommandStep(('dbt', 'seed', '--full-refresh')),
        CommandStep(('dbt', 'run')),
        CommandStep(('dbt', 'docs', 'generate')),
    ),
    final=CommandStep(
        ('dbt', 'docs', 'serve', '--host', '{DBT_DOCS_HOST}', '--port', '{DBT_DOCS_PORT}')
    ),
)

# ============================================================================
# Main
# ============================================================================

main = container_plan_main(_PLAN, command_name=build_command_plane_tool_text('tools.dbt.run'))

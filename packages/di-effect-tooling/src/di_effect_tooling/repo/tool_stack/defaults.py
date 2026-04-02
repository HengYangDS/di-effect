"""Shared defaults for tool-stack paths and project names.

Responsibility: Provide canonical tool-stack identifiers across the repo.
Usage: Import these constants instead of hard-coding compose paths or project names.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AGENTIC_COMPOSE_PROJECT_NAME',
    'AGENTIC_COMPOSE_REL',
    'AGENTIC_COMPOSE_REL_PATH',
    'AIRFLOW_COMPOSE_PROJECT_NAME',
    'AIRFLOW_COMPOSE_REL',
    'AIRFLOW_COMPOSE_REL_PATH',
    'AUTONOMY_CI_GATE_SERVICE',
    'AUTONOMY_COMPOSE_PROJECT_NAME',
    'AUTONOMY_COMPOSE_REL',
    'AUTONOMY_COMPOSE_REL_PATH',
    'AUTONOMY_GATE_AUX_SERVICES',
    'AUTONOMY_REQUIRED_SERVICES',
    'AUTONOMY_RUNTIME_SERVICE',
    'DATAHUB_COMPOSE_PROJECT_NAME',
    'DATAHUB_COMPOSE_REL',
    'DATAHUB_COMPOSE_REL_PATH',
    'DBT_PROJECT_REL',
    'DBT_PROJECT_REL_PATH',
    'DBT_PROFILES_REL',
    'DBT_PROFILES_REL_PATH',
    'INTEGRATION_COMPOSE_PROJECT_NAME',
    'INTEGRATION_COMPOSE_REL',
    'INTEGRATION_COMPOSE_REL_PATH',
    'LINEAGE_COMPOSE_PROJECT_NAME',
    'LINEAGE_COMPOSE_REL',
    'LINEAGE_COMPOSE_REL_PATH',
    'LINEAGE_MARQUEZ_CONFIG_REL',
    'LINEAGE_MARQUEZ_CONFIG_REL_PATH',
    'LINEAGE_MARQUEZ_RUNTIME_SERVICE',
    'TEMPORAL_COMPOSE_PROJECT_NAME',
    'TEMPORAL_COMPOSE_REL',
    'TEMPORAL_COMPOSE_REL_PATH',
    'TEMPORAL_REQUIRED_SERVICES',
    'TOOLS_COMPOSE_GLOBS',
    'TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS',
    'TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS',
    'TOOLS_ROOT_REL',
    'TOOLS_ROOT_REL_PATH',
    'YOUTRACK_COMPOSE_PROJECT_NAME',
    'YOUTRACK_COMPOSE_REL',
    'YOUTRACK_COMPOSE_REL_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

TOOLS_ROOT_REL_PATH = Path('tools')
TOOLS_ROOT_REL = TOOLS_ROOT_REL_PATH.as_posix()

TOOLS_COMPOSE_GLOBS = ('docker-compose*.yml', 'docker-compose*.yaml')

# Files that consume tools env keys directly rather than through compose service
# environment aliasing.
DBT_PROJECT_REL_PATH = TOOLS_ROOT_REL_PATH / 'dbt' / 'dbt_project.yml'
DBT_PROJECT_REL = DBT_PROJECT_REL_PATH.as_posix()
DBT_PROFILES_REL_PATH = TOOLS_ROOT_REL_PATH / 'dbt' / 'profiles.yml'
DBT_PROFILES_REL = DBT_PROFILES_REL_PATH.as_posix()
TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS = (
    DBT_PROJECT_REL_PATH,
    DBT_PROFILES_REL_PATH,
)

# Files that must not carry their own inline env defaults because the canonical
# defaults live in the tracked tools env example.
LINEAGE_MARQUEZ_CONFIG_REL_PATH = TOOLS_ROOT_REL_PATH / 'lineage' / 'marquez.yml'
LINEAGE_MARQUEZ_CONFIG_REL = LINEAGE_MARQUEZ_CONFIG_REL_PATH.as_posix()
TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS = (LINEAGE_MARQUEZ_CONFIG_REL_PATH,)

AGENTIC_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'agentic' / 'docker-compose.agentic-tools.yml'
AGENTIC_COMPOSE_REL = AGENTIC_COMPOSE_REL_PATH.as_posix()
AGENTIC_COMPOSE_PROJECT_NAME = 'di-effect-agentic-tools'

AIRFLOW_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'airflow' / 'docker-compose.airflow.yml'
AIRFLOW_COMPOSE_REL = AIRFLOW_COMPOSE_REL_PATH.as_posix()
AIRFLOW_COMPOSE_PROJECT_NAME = 'di-effect-airflow'

AUTONOMY_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'autonomy' / 'docker-compose.autonomy-dev.yml'
AUTONOMY_COMPOSE_REL = AUTONOMY_COMPOSE_REL_PATH.as_posix()
AUTONOMY_COMPOSE_PROJECT_NAME = 'di-effect-autonomy'
AUTONOMY_RUNTIME_SERVICE = 'runtime'
AUTONOMY_GATE_AUX_SERVICES = ('gate-dev', 'gate-ci', 'gate-docs', 'gate-security')
AUTONOMY_REQUIRED_SERVICES = (AUTONOMY_RUNTIME_SERVICE, *AUTONOMY_GATE_AUX_SERVICES)
AUTONOMY_CI_GATE_SERVICE = 'gate-ci'

DATAHUB_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'datahub' / 'docker-compose.datahub.yml'
DATAHUB_COMPOSE_REL = DATAHUB_COMPOSE_REL_PATH.as_posix()
DATAHUB_COMPOSE_PROJECT_NAME = 'di-effect-datahub'

TEMPORAL_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'autonomy' / 'docker-compose.temporal.yml'
TEMPORAL_COMPOSE_REL = TEMPORAL_COMPOSE_REL_PATH.as_posix()
TEMPORAL_COMPOSE_PROJECT_NAME = 'di-effect-temporal'
TEMPORAL_REQUIRED_SERVICES = (
    'temporal-postgres',
    'temporal',
    'temporal-ui',
    'temporal-worker',
)

INTEGRATION_COMPOSE_REL_PATH = (
    TOOLS_ROOT_REL_PATH / 'integration' / 'docker-compose.integration.yml'
)
INTEGRATION_COMPOSE_REL = INTEGRATION_COMPOSE_REL_PATH.as_posix()
INTEGRATION_COMPOSE_PROJECT_NAME = 'di-effect-integration'

LINEAGE_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'lineage' / 'docker-compose.marquez.yml'
LINEAGE_COMPOSE_REL = LINEAGE_COMPOSE_REL_PATH.as_posix()
LINEAGE_COMPOSE_PROJECT_NAME = 'di-effect-lineage'
LINEAGE_MARQUEZ_RUNTIME_SERVICE = 'marquez'

YOUTRACK_COMPOSE_REL_PATH = TOOLS_ROOT_REL_PATH / 'youtrack' / 'docker-compose.youtrack.yml'
YOUTRACK_COMPOSE_REL = YOUTRACK_COMPOSE_REL_PATH.as_posix()
YOUTRACK_COMPOSE_PROJECT_NAME = 'di-effect-youtrack'

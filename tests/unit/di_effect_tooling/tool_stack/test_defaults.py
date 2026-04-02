"""Tests for di_effect_tooling.repo.tool_stack.defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.tool_stack.compose_metadata import compose_project_name
from di_effect_tooling.repo.tool_stack.defaults import AGENTIC_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AGENTIC_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import AGENTIC_COMPOSE_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_GATE_AUX_SERVICES
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_REQUIRED_SERVICES
from di_effect_tooling.repo.tool_stack.defaults import DATAHUB_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import DATAHUB_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import DATAHUB_COMPOSE_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import DBT_PROFILES_REL
from di_effect_tooling.repo.tool_stack.defaults import DBT_PROFILES_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import DBT_PROJECT_REL
from di_effect_tooling.repo.tool_stack.defaults import DBT_PROJECT_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import INTEGRATION_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import INTEGRATION_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import LINEAGE_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import LINEAGE_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import LINEAGE_MARQUEZ_CONFIG_REL
from di_effect_tooling.repo.tool_stack.defaults import LINEAGE_MARQUEZ_CONFIG_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import LINEAGE_MARQUEZ_RUNTIME_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_COMPOSE_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_COMPOSE_GLOBS
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_ROOT_REL
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_ROOT_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import YOUTRACK_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import YOUTRACK_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import YOUTRACK_COMPOSE_REL_PATH

# ============================================================================
# Tests
# ============================================================================


def test_tool_stack_path_defaults_are_canonical():
    assert TOOLS_ROOT_REL_PATH.as_posix() == TOOLS_ROOT_REL == 'tools'
    assert AGENTIC_COMPOSE_REL_PATH.as_posix() == AGENTIC_COMPOSE_REL
    assert AUTONOMY_COMPOSE_REL_PATH.as_posix() == AUTONOMY_COMPOSE_REL
    assert DATAHUB_COMPOSE_REL_PATH.as_posix() == DATAHUB_COMPOSE_REL
    assert TEMPORAL_COMPOSE_REL_PATH.as_posix() == TEMPORAL_COMPOSE_REL
    assert YOUTRACK_COMPOSE_REL_PATH.as_posix() == YOUTRACK_COMPOSE_REL
    assert DBT_PROJECT_REL_PATH.as_posix() == DBT_PROJECT_REL
    assert DBT_PROFILES_REL_PATH.as_posix() == DBT_PROFILES_REL
    assert LINEAGE_MARQUEZ_CONFIG_REL_PATH.as_posix() == LINEAGE_MARQUEZ_CONFIG_REL


def test_tool_stack_project_name_defaults_are_canonical():
    expected = (
        (AGENTIC_COMPOSE_REL, AGENTIC_COMPOSE_PROJECT_NAME),
        (AUTONOMY_COMPOSE_REL, AUTONOMY_COMPOSE_PROJECT_NAME),
        (DATAHUB_COMPOSE_REL, DATAHUB_COMPOSE_PROJECT_NAME),
        (TEMPORAL_COMPOSE_REL, TEMPORAL_COMPOSE_PROJECT_NAME),
        (INTEGRATION_COMPOSE_REL, INTEGRATION_COMPOSE_PROJECT_NAME),
        (LINEAGE_COMPOSE_REL, LINEAGE_COMPOSE_PROJECT_NAME),
        (YOUTRACK_COMPOSE_REL, YOUTRACK_COMPOSE_PROJECT_NAME),
    )
    assert all(
        compose_project_name(compose_rel, fallback=project_name) == project_name
        for compose_rel, project_name in expected
    )


def test_tool_stack_contract_defaults_cover_direct_env_consumers():
    assert TOOLS_COMPOSE_GLOBS == ('docker-compose*.yml', 'docker-compose*.yaml')
    assert DBT_PROJECT_REL_PATH in TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
    assert DBT_PROFILES_REL_PATH in TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
    assert LINEAGE_MARQUEZ_CONFIG_REL_PATH in TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS
    assert LINEAGE_MARQUEZ_RUNTIME_SERVICE == 'marquez'


def test_autonomy_service_defaults_are_canonical():
    assert AUTONOMY_CI_GATE_SERVICE == 'gate-ci'
    assert AUTONOMY_GATE_AUX_SERVICES == ('gate-dev', 'gate-ci', 'gate-docs', 'gate-security')
    assert ('runtime', *AUTONOMY_GATE_AUX_SERVICES) == AUTONOMY_REQUIRED_SERVICES

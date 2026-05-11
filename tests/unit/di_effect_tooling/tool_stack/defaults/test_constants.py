"""Tests for concrete di_effect_tooling.repo.tool_stack.defaults constants."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.tool_stack.defaults as defaults
from di_effect_tooling.repo.tool_stack.compose.identity import compose_project_name

# ============================================================================
# Tests
# ============================================================================


def test_tool_stack_path_defaults_are_canonical() -> None:
    assert defaults.TOOLS_ROOT_REL_PATH.as_posix() == defaults.TOOLS_ROOT_REL == 'tools'
    assert defaults.AGENTIC_COMPOSE_REL_PATH.as_posix() == defaults.AGENTIC_COMPOSE_REL
    assert defaults.AUTONOMY_COMPOSE_REL_PATH.as_posix() == defaults.AUTONOMY_COMPOSE_REL
    assert defaults.DATAHUB_COMPOSE_REL_PATH.as_posix() == defaults.DATAHUB_COMPOSE_REL
    assert defaults.TEMPORAL_COMPOSE_REL_PATH.as_posix() == defaults.TEMPORAL_COMPOSE_REL
    assert defaults.DBT_PROJECT_REL_PATH.as_posix() == defaults.DBT_PROJECT_REL
    assert defaults.DBT_PROFILES_REL_PATH.as_posix() == defaults.DBT_PROFILES_REL
    assert (
        defaults.LINEAGE_MARQUEZ_CONFIG_REL_PATH.as_posix() == defaults.LINEAGE_MARQUEZ_CONFIG_REL
    )


def test_tool_stack_project_name_defaults_are_canonical() -> None:
    expected = (
        (defaults.AGENTIC_COMPOSE_REL, defaults.AGENTIC_COMPOSE_PROJECT_NAME),
        (defaults.AUTONOMY_COMPOSE_REL, defaults.AUTONOMY_COMPOSE_PROJECT_NAME),
        (defaults.DATAHUB_COMPOSE_REL, defaults.DATAHUB_COMPOSE_PROJECT_NAME),
        (defaults.TEMPORAL_COMPOSE_REL, defaults.TEMPORAL_COMPOSE_PROJECT_NAME),
        (defaults.INTEGRATION_COMPOSE_REL, defaults.INTEGRATION_COMPOSE_PROJECT_NAME),
        (defaults.LINEAGE_COMPOSE_REL, defaults.LINEAGE_COMPOSE_PROJECT_NAME),
    )
    assert all(
        compose_project_name(compose_rel, fallback=project_name) == project_name
        for compose_rel, project_name in expected
    )


def test_tool_stack_contract_defaults_cover_direct_env_consumers() -> None:
    assert defaults.TOOLS_COMPOSE_GLOBS == ('docker-compose*.yml', 'docker-compose*.yaml')
    assert defaults.DBT_PROJECT_REL_PATH in defaults.TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
    assert defaults.DBT_PROFILES_REL_PATH in defaults.TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
    assert (
        defaults.LINEAGE_MARQUEZ_CONFIG_REL_PATH
        in defaults.TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS
    )
    assert defaults.LINEAGE_MARQUEZ_RUNTIME_SERVICE == 'marquez'


def test_autonomy_service_defaults_are_canonical() -> None:
    assert defaults.AUTONOMY_CI_GATE_SERVICE == 'gate-ci'
    assert defaults.TEMPORAL_AUTONOMY_TASK_QUEUE == defaults.AUTONOMY_COMPOSE_PROJECT_NAME
    assert defaults.AUTONOMY_GATE_AUX_SERVICES == (
        'gate-dev',
        'gate-ci',
        'gate-docs',
        'gate-security',
    )
    assert ('runtime', *defaults.AUTONOMY_GATE_AUX_SERVICES) == defaults.AUTONOMY_REQUIRED_SERVICES

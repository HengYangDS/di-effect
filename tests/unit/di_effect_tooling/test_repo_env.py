"""Tests for di_effect_tooling.repo.env."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.env.assembly import load_runtime_env
from di_effect_tooling.repo.env.files import load_repo_env_values
from di_effect_tooling.repo.env.files import merge_process_env
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL_PATH
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_REL_DIR_PATH
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL_PATH
from di_effect_tooling.repo.env.resolution import resolve_env_file
from di_effect_tooling.repo.env.resolution import resolve_env_file_layers
from di_effect_tooling.repo.env.resolution import resolve_tools_env_cli_file
from di_effect_tooling.repo.env.resolution import resolve_tools_env_file
from di_effect_tooling.repo.env.schema.endpoints import INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS
from di_effect_tooling.repo.env.schema.endpoints import TOOLS_ENV_DATAHUB_KAFKA_CONTRACT
from di_effect_tooling.repo.env.schema.sections import TOOLS_ENV_DAG_SECTION_ORDER
from di_effect_tooling.repo.env.schema.sections import TOOLS_ENV_LOCAL_POINTER_KEYS
from di_effect_tooling.repo.env.schema.sections import TOOLS_ENV_SECTION_ORDER

# ============================================================================
# Tests
# ============================================================================


def test_resolve_env_file_prefers_config_local(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    local_path = env_dir / INTEGRATION_ENV_LOCAL_REL_PATH.name
    local_path.write_text('A=1\n', encoding='utf-8')
    (env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name).write_text('A=0\n', encoding='utf-8')

    assert resolve_env_file(root) == local_path


def test_merge_process_env_uses_process_env_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_ENV_FROM_PROCESS', 'process')

    env = merge_process_env()

    assert env['DI_EFFECT_ENV_FROM_PROCESS'] == 'process'


def test_merge_process_env_applies_overrides_before_defaults() -> None:
    env = merge_process_env(
        {'BASE': 'override', 'EXTRA': '1'},
        defaults={'BASE': 'default', 'KEEP': 'default'},
        source_env={'BASE': 'process', 'KEEP': 'process'},
    )

    assert env == {
        'BASE': 'override',
        'EXTRA': '1',
        'KEEP': 'process',
    }


def test_resolve_env_file_falls_back_to_config_example(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name
    example_path.write_text('A=0\n', encoding='utf-8')

    assert resolve_env_file(root) == example_path


def test_resolve_env_file_ignores_repo_root_retired_files(tmp_path: Path) -> None:
    root = tmp_path
    (root / '.env.integration.local').write_text('A=1\n', encoding='utf-8')
    (root / '.env.integration.example').write_text('A=0\n', encoding='utf-8')

    assert resolve_env_file(root) is None


def test_resolve_tools_env_file_prefers_config_local(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / TOOLS_ENV_LOCAL_REL_PATH.parent
    env_dir.mkdir(parents=True, exist_ok=True)
    local_path = env_dir / TOOLS_ENV_LOCAL_REL_PATH.name
    local_path.write_text('A=1\n', encoding='utf-8')
    (env_dir / TOOLS_ENV_EXAMPLE_REL_PATH.name).write_text('A=0\n', encoding='utf-8')

    assert resolve_tools_env_file(root) == local_path


def test_resolve_tools_env_file_falls_back_to_config_example(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / TOOLS_ENV_EXAMPLE_REL_PATH.parent
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / TOOLS_ENV_EXAMPLE_REL_PATH.name
    example_path.write_text('A=0\n', encoding='utf-8')

    assert resolve_tools_env_file(root) == example_path


def test_resolve_tools_env_file_falls_back_to_primary_worktree_local_when_task_missing_local(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary_root = tmp_path / 'di-effect'
    task_root = tmp_path / 'di-effect-task-demo'
    primary_env_dir = primary_root / TOOLS_ENV_LOCAL_REL_PATH.parent
    task_env_dir = task_root / TOOLS_ENV_EXAMPLE_REL_PATH.parent
    primary_env_dir.mkdir(parents=True, exist_ok=True)
    task_env_dir.mkdir(parents=True, exist_ok=True)
    primary_local_path = primary_env_dir / TOOLS_ENV_LOCAL_REL_PATH.name
    primary_local_path.write_text('A=primary-local\n', encoding='utf-8')
    (task_env_dir / TOOLS_ENV_EXAMPLE_REL_PATH.name).write_text(
        'A=task-example\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        'di_effect_tooling.repo.env.resolution._resolve_primary_worktree_root',
        lambda _root: primary_root.resolve(),
    )

    assert resolve_tools_env_file(task_root) == primary_local_path.resolve()


def test_resolve_tools_env_file_honors_explicit_override(tmp_path: Path) -> None:
    root = tmp_path
    explicit = root / 'custom-tools.env'
    explicit.write_text('A=1\n', encoding='utf-8')

    assert resolve_tools_env_file(root, str(explicit)) == explicit.resolve()


def test_resolve_env_file_honors_relative_override_from_repo_root(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / 'configs'
    env_dir.mkdir(parents=True, exist_ok=True)
    explicit = env_dir / 'custom.env'
    explicit.write_text('A=1\n', encoding='utf-8')

    assert resolve_env_file(root, 'configs/custom.env') == explicit.resolve()


def test_resolve_tools_env_file_honors_relative_override_from_repo_root(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / 'configs'
    env_dir.mkdir(parents=True, exist_ok=True)
    explicit = env_dir / 'custom-tools.env'
    explicit.write_text('A=1\n', encoding='utf-8')

    assert resolve_tools_env_file(root, 'configs/custom-tools.env') == explicit.resolve()


def test_runtime_env_path_constants_are_canonical() -> None:
    assert TOOLS_ENV_LOCAL_REL_PATH.as_posix() == TOOLS_ENV_LOCAL_REL
    assert TOOLS_ENV_EXAMPLE_REL_PATH.as_posix() == TOOLS_ENV_EXAMPLE_REL
    assert INTEGRATION_ENV_LOCAL_REL_PATH.as_posix() == INTEGRATION_ENV_LOCAL_REL
    assert INTEGRATION_ENV_EXAMPLE_REL_PATH.as_posix() == INTEGRATION_ENV_EXAMPLE_REL
    assert TOOLS_ENV_LOCAL_REL == '.config/env/tools/.env.tools.local'
    assert TOOLS_ENV_EXAMPLE_REL == '.config/env/tools/.env.tools.example'
    assert INTEGRATION_ENV_LOCAL_REL == '.config/env/integration/.env.integration.local'
    assert INTEGRATION_ENV_EXAMPLE_REL == '.config/env/integration/.env.integration.example'


def test_integration_tools_env_allowed_differences_are_explicit() -> None:
    assert INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS == (
        'DI_EFFECT_IT_POSTGRES_DSN',
        'DI_EFFECT_IT_MYSQL_HOST',
        'DI_EFFECT_IT_MSSQL_DSN',
        'DI_EFFECT_IT_REDIS_URL',
        'DI_EFFECT_IT_KAFKA_BOOTSTRAP',
        'DI_EFFECT_IT_RABBITMQ_URL',
        'DI_EFFECT_IT_DOLPHINDB_URL',
    )


def test_resolve_env_file_honors_explicit_override(tmp_path: Path) -> None:
    root = tmp_path
    explicit = root / 'custom.env'
    explicit.write_text('A=1\n', encoding='utf-8')

    assert resolve_env_file(root, str(explicit)) == explicit.resolve()


def test_resolve_env_file_layers_merges_example_before_local(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name
    local_path = env_dir / INTEGRATION_ENV_LOCAL_REL_PATH.name
    example_path.write_text('A=example\nB=example\n', encoding='utf-8')
    local_path.write_text('B=local\n', encoding='utf-8')

    assert resolve_env_file_layers(root) == (example_path.resolve(), local_path.resolve())


def test_resolve_env_file_layers_honors_explicit_local_override_with_example_fallback(
    tmp_path: Path,
) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name
    local_path = env_dir / INTEGRATION_ENV_LOCAL_REL_PATH.name
    example_path.write_text('A=example\n', encoding='utf-8')
    local_path.write_text('B=local\n', encoding='utf-8')

    assert resolve_env_file_layers(root, INTEGRATION_ENV_LOCAL_REL) == (
        example_path.resolve(),
        local_path.resolve(),
    )


def test_load_runtime_env_merges_base_env_with_resolved_overlay(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    local_path = env_dir / INTEGRATION_ENV_LOCAL_REL_PATH.name
    local_path.write_text('B=2\n', encoding='utf-8')

    env, env_file = load_runtime_env(
        root=root,
        base_env={'A': '1'},
    )

    assert env == {'A': '1', 'B': '2'}
    assert env_file == local_path


def test_load_runtime_env_merges_layered_integration_env_files(tmp_path: Path) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name
    local_path = env_dir / INTEGRATION_ENV_LOCAL_REL_PATH.name
    example_path.write_text('A=example\nB=example\n', encoding='utf-8')
    local_path.write_text('B=local\nC=local\n', encoding='utf-8')

    env, env_file = load_runtime_env(
        root=root,
        base_env={'BASE': '1'},
        resolver=resolve_env_file_layers,
    )

    assert env == {
        'BASE': '1',
        'A': 'example',
        'B': 'local',
        'C': 'local',
    }
    assert env_file == local_path


def test_load_runtime_env_honors_no_env_file(tmp_path: Path) -> None:
    env, env_file = load_runtime_env(
        root=tmp_path,
        base_env={'A': '1'},
        no_env_file=True,
    )

    assert env == {'A': '1'}
    assert env_file is None


def test_load_runtime_env_raises_when_required_explicit_env_file_is_missing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='Env file not found:'):
        load_runtime_env(
            root=tmp_path,
            env_file='configs/missing.env',
            require_existing_env_file=True,
        )


def test_load_runtime_env_treats_default_env_file_literal_as_implicit_default(
    tmp_path: Path,
) -> None:
    root = tmp_path
    env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name
    example_path.write_text('B=2\n', encoding='utf-8')

    env, env_file = load_runtime_env(
        root=root,
        base_env={'A': '1'},
        env_file=INTEGRATION_ENV_LOCAL_REL,
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
    )

    assert env == {'A': '1', 'B': '2'}
    assert env_file == example_path


def test_load_repo_env_values_prefers_tools_local_then_example_before_integration_example(
    tmp_path: Path,
) -> None:
    root = tmp_path
    tools_env_dir = root / TOOLS_ENV_LOCAL_REL_PATH.parent
    integration_env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    tools_env_dir.mkdir(parents=True, exist_ok=True)
    integration_env_dir.mkdir(parents=True, exist_ok=True)
    (tools_env_dir / TOOLS_ENV_LOCAL_REL_PATH.name).write_text(
        'SHARED=tools-local\nLOCAL_ONLY=1\n',
        encoding='utf-8',
    )
    (tools_env_dir / TOOLS_ENV_EXAMPLE_REL_PATH.name).write_text(
        'SHARED=tools-example\nTOOLS_ONLY=1\n',
        encoding='utf-8',
    )
    (integration_env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name).write_text(
        'SHARED=integration-example\nINTEGRATION_ONLY=1\n',
        encoding='utf-8',
    )

    values = load_repo_env_values(root)

    assert values == {
        'SHARED': 'tools-local',
        'LOCAL_ONLY': '1',
        'TOOLS_ONLY': '1',
        'INTEGRATION_ONLY': '1',
    }


def test_load_repo_env_values_ignores_integration_local_overrides(tmp_path: Path) -> None:
    root = tmp_path
    integration_env_dir = root / INTEGRATION_ENV_REL_DIR_PATH
    integration_env_dir.mkdir(parents=True, exist_ok=True)
    (integration_env_dir / INTEGRATION_ENV_LOCAL_REL_PATH.name).write_text(
        'SHARED=integration-local\nLOCAL_INTEGRATION_ONLY=1\n',
        encoding='utf-8',
    )
    (integration_env_dir / INTEGRATION_ENV_EXAMPLE_REL_PATH.name).write_text(
        'SHARED=integration-example\nINTEGRATION_ONLY=1\n',
        encoding='utf-8',
    )

    values = load_repo_env_values(root)

    assert values == {
        'SHARED': 'integration-example',
        'INTEGRATION_ONLY': '1',
    }


def test_load_repo_env_values_falls_back_to_primary_tools_local_when_task_missing_local(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary_root = tmp_path / 'di-effect'
    task_root = tmp_path / 'di-effect-task-demo'
    primary_env_dir = primary_root / TOOLS_ENV_LOCAL_REL_PATH.parent
    task_env_dir = task_root / TOOLS_ENV_EXAMPLE_REL_PATH.parent
    primary_env_dir.mkdir(parents=True, exist_ok=True)
    task_env_dir.mkdir(parents=True, exist_ok=True)
    (primary_env_dir / TOOLS_ENV_LOCAL_REL_PATH.name).write_text(
        'SHARED=primary-local\nLOCAL_ONLY=1\n',
        encoding='utf-8',
    )
    (task_env_dir / TOOLS_ENV_EXAMPLE_REL_PATH.name).write_text(
        'SHARED=task-example\nTOOLS_ONLY=1\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        'di_effect_tooling.repo.env.resolution._resolve_primary_worktree_root',
        lambda _root: primary_root.resolve(),
    )

    values = load_repo_env_values(task_root)

    assert values == {
        'SHARED': 'primary-local',
        'LOCAL_ONLY': '1',
        'TOOLS_ONLY': '1',
    }


def test_resolve_tools_env_cli_file_falls_back_to_example_for_canonical_default(
    tmp_path: Path,
) -> None:
    root = tmp_path
    env_dir = root / TOOLS_ENV_EXAMPLE_REL_PATH.parent
    env_dir.mkdir(parents=True, exist_ok=True)
    example_path = env_dir / TOOLS_ENV_EXAMPLE_REL_PATH.name
    example_path.write_text('A=1\n', encoding='utf-8')

    assert resolve_tools_env_cli_file(root, TOOLS_ENV_LOCAL_REL) == example_path


def test_tools_env_contract_constants_are_defined() -> None:
    assert TOOLS_ENV_LOCAL_POINTER_KEYS
    assert TOOLS_ENV_DAG_SECTION_ORDER == ('Airflow', 'Dagster', 'Prefect', 'DolphinScheduler')
    assert TOOLS_ENV_DATAHUB_KAFKA_CONTRACT == {
        'internal_port_key': 'DATAHUB_KAFKA_INTERNAL_PORT',
        'broker_port_key': 'DATAHUB_KAFKA_BROKER_PORT',
        'host_port_key': 'DATAHUB_KAFKA_BROKER_HOST_PORT',
        'bootstrap_key': 'DATAHUB_KAFKA_BOOTSTRAP_SERVER',
        'advertised_listeners_key': 'DATAHUB_KAFKA_ADVERTISED_LISTENERS',
        'internal_host': 'broker',
        'external_host': 'localhost',
    }
    for title in TOOLS_ENV_DAG_SECTION_ORDER:
        assert title in TOOLS_ENV_SECTION_ORDER


def test_tools_env_section_order_keeps_capability_domains_adjacent() -> None:
    positions = {title: index for index, title in enumerate(TOOLS_ENV_SECTION_ORDER)}
    assert (
        positions['Agentic Toolchain Runtime (OpenSpec)']
        < positions['MCP Shared Runtime (Optional)']
    )
    assert positions['MCP Shared Runtime (Optional)'] < positions['Temporal Runtime']
    assert positions['Shared Integration Connections'] < positions['Airflow']
    assert positions['DolphinScheduler'] < positions['DBT']
    assert positions['Lineage (Marquez)'] < positions['Metabase']
    assert positions['Metabase'] < positions['Superset']
    assert (
        positions['GitLab (Authority Projection)']
        < positions['Work-Tracking Stability Gates (Optional)']
    )

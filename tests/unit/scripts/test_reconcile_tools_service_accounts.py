"""Tests for scripts.maintenance.reconcile_tools_service_accounts."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from scripts.maintenance import reconcile_tools_service_accounts as module

# ============================================================================
# Tests
# ============================================================================


def test_run_rejects_blank_legacy_service_user() -> None:
    args = SimpleNamespace(
        env_file=None,
        legacy_service_user='   ',
        start_stacks=False,
        verify=False,
    )
    with pytest.raises(module.typer.BadParameter, match='--legacy-service-user must be non-empty'):
        module._run(args)  # noqa: SLF001


def test_build_postgres_role_sql_contains_idempotent_grants() -> None:
    sql = module._build_postgres_role_sql(  # noqa: SLF001
        role_name='service',
        role_password="p'ass",
        db_name='db',
    )

    assert "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service')" in sql
    assert "EXECUTE 'CREATE ROLE \"service\" LOGIN PASSWORD ''p''''ass'''" in sql
    assert "EXECUTE 'ALTER ROLE \"service\" LOGIN PASSWORD ''p''''ass'''" in sql
    assert 'GRANT ALL PRIVILEGES ON DATABASE "db" TO "service";' in sql
    assert '\\connect "db"' in sql
    assert (
        'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO "service";'
        in sql
    )


def test_build_mysql_user_sql_deduplicates_users() -> None:
    sql = module._build_mysql_user_sql(  # noqa: SLF001
        db_name='app_db',
        user_specs=(
            ('service', 'secret'),
            ('service', 'secret'),
            ('app', 'secret'),
        ),
    )

    assert sql.count("CREATE USER IF NOT EXISTS 'service'@'%' IDENTIFIED BY 'secret';") == 1
    assert sql.count("CREATE USER IF NOT EXISTS 'app'@'%' IDENTIFIED BY 'secret';") == 1
    assert "GRANT ALL PRIVILEGES ON `app_db`.* TO 'service'@'%';" in sql
    assert sql.endswith('\n')


def test_run_dispatches_reconciliation_steps(monkeypatch, tmp_path) -> None:
    env_path = tmp_path / '.env.tools.local'
    env_values = {
        'DI_EFFECT_TOOLS_SERVICE_USER': 'service',
        'DI_EFFECT_TOOLS_SERVICE_PASSWORD': 'secret',
        'DI_EFFECT_IT_POSTGRES_DB': 'db',
        'DI_EFFECT_IT_MYSQL_DATABASE': 'app_db',
        'DI_EFFECT_IT_MYSQL_USER': 'service',
        'DI_EFFECT_IT_MYSQL_PASSWORD': 'secret',
        'DI_EFFECT_IT_MYSQL_BOOTSTRAP_USERS': 'app',
        'MARQUEZ_DB_USER': 'service',
        'MARQUEZ_DB_PASSWORD': 'secret',
        'MARQUEZ_DB_NAME': 'marquez',
        'DATAHUB_DB_NAME': 'datahub',
        'DATAHUB_DB_USER': 'service',
        'DATAHUB_DB_PASSWORD': 'secret',
        'DATAHUB_CDC_USER': 'service',
        'DATAHUB_CDC_PASSWORD': 'secret',
    }
    calls = []

    monkeypatch.setattr(module, 'find_executable', lambda _name: 'docker')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_tools_env_cli_file', lambda root, env_file: env_path)  # noqa: ARG005
    monkeypatch.setattr(module, 'load_env_file', lambda path: env_values)  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_compose_up',
        lambda root, path, compose, services: calls.append(('up', compose, tuple(services))) or 0,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_retry',
        lambda label, operation, **kwargs: calls.append(('retry', label)) or operation(),  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_ensure_postgres_role',
        lambda **kwargs: (
            calls.append(('ensure_pg', kwargs['compose_file'], kwargs['service_name'])) or 0
        ),
    )
    monkeypatch.setattr(
        module,
        '_ensure_mysql_users',
        lambda **kwargs: (
            calls.append(('ensure_mysql', kwargs['compose_file'], kwargs['service_name'])) or 0
        ),
    )
    monkeypatch.setattr(
        module,
        '_ensure_rabbitmq_user',
        lambda **kwargs: calls.append(('ensure_rabbitmq', kwargs['compose_file'])) or 0,
    )
    monkeypatch.setattr(
        module,
        '_verify_postgres_login',
        lambda **kwargs: (
            calls.append(('verify_pg', kwargs['compose_file'], kwargs['service_name'])) or 0
        ),
    )
    monkeypatch.setattr(
        module,
        '_verify_mysql_login',
        lambda **kwargs: (
            calls.append(('verify_mysql', kwargs['compose_file'], kwargs['service_name'])) or 0
        ),
    )
    monkeypatch.setattr(
        module,
        '_verify_rabbitmq_login',
        lambda **kwargs: calls.append(('verify_rabbitmq', kwargs['compose_file'])) or 0,
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            env_file=None,
            legacy_service_user='user',
            start_stacks=True,
            verify=True,
        )
    )

    assert exit_code == 0
    assert ('up', module.INTEGRATION_COMPOSE, ('postgres', 'mysql', 'rabbitmq')) in calls
    assert ('up', module.LINEAGE_COMPOSE, ('marquez-db',)) in calls
    assert ('up', module.DATAHUB_COMPOSE, ('mysql',)) in calls
    assert ('ensure_pg', module.INTEGRATION_COMPOSE, 'postgres') in calls
    assert ('ensure_mysql', module.INTEGRATION_COMPOSE, 'mysql') in calls
    assert ('ensure_rabbitmq', module.INTEGRATION_COMPOSE) in calls
    assert ('ensure_pg', module.LINEAGE_COMPOSE, 'marquez-db') in calls
    assert ('ensure_mysql', module.DATAHUB_COMPOSE, 'mysql') in calls
    assert ('verify_pg', module.INTEGRATION_COMPOSE, 'postgres') in calls
    assert ('verify_mysql', module.INTEGRATION_COMPOSE, 'mysql') in calls
    assert ('verify_rabbitmq', module.INTEGRATION_COMPOSE) in calls
    assert ('verify_pg', module.LINEAGE_COMPOSE, 'marquez-db') in calls
    assert ('verify_mysql', module.DATAHUB_COMPOSE, 'mysql') in calls

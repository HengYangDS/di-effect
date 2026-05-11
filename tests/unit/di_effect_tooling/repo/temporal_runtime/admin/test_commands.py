"""Tests for Temporal admin command helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess

import pytest

import di_effect_tooling.repo.temporal_runtime.admin.commands as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_setup_postgres_from_env_builds_schema_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def _fake_run_command(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        calls.append(list(command))
        return subprocess.CompletedProcess(command, 0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    result = module.setup_postgres_from_env(
        TestNamespace(
            plugin='postgres12',
            endpoint='postgres',
            port='5432',
            user='temporal',
            password='secret',
            database='temporal',
            visibility_db='temporal_visibility',
            schema_root='/schema/postgresql/v12',
            timeout_seconds=10,
            dry_run=False,
        )
    )

    assert result == 0
    assert len(calls) == 4
    assert calls[0][:2] == ['temporal-sql-tool', '--plugin']
    assert 'setup-schema' in calls[0]
    assert 'update-schema' in calls[1]
    assert '/schema/postgresql/v12/visibility/versioned' in calls[3]


def test_create_namespace_from_env_creates_when_describe_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def _fake_run_command(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        calls.append(list(command))
        return subprocess.CompletedProcess(command, 1 if len(calls) == 1 else 0, '', '')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    result = module.create_namespace_from_env(
        TestNamespace(
            address='temporal:7233',
            namespace='di-effect',
            retention='168h',
            description='repo namespace',
            owner_email='platform@example.local',
            data='managed_by:di-effect',
            allow_noncanonical_namespace=False,
            timeout_seconds=10,
            dry_run=False,
        )
    )

    assert result == 0
    assert calls[0] == [
        'temporal',
        '--address',
        'temporal:7233',
        'operator',
        'namespace',
        'describe',
        '--namespace',
        'di-effect',
    ]
    assert 'create' in calls[1]
    assert '--retention' in calls[1]


def test_create_namespace_from_env_rejects_noncanonical_namespace() -> None:
    result = module.create_namespace_from_env(
        TestNamespace(
            address='temporal:7233',
            namespace='default',
            retention='168h',
            description='',
            owner_email='',
            data='',
            allow_noncanonical_namespace=False,
            timeout_seconds=10,
            dry_run=False,
        )
    )

    assert result == 2

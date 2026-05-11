"""Tests for integration runtime context helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.integration.runtime.context as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_build_integration_runtime_context_resolves_env_compose_and_profiles(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    compose_file = tmp_path / 'tools' / 'autonomy' / 'docker-compose.integration.yml'
    resolved_env = tmp_path / '.config' / 'env' / 'integration' / '.env.local'
    ensure_calls = []

    monkeypatch.setattr(
        module,
        'load_runtime_env',
        lambda **kwargs: (
            {
                **dict(kwargs['base_env']),
                'BASE': '1',
                'COMPOSE_PARALLEL_LIMIT': '2',
            },
            resolved_env,
        ),
    )
    monkeypatch.setattr(
        module, 'ensure_duckdb_path', lambda env, root: ensure_calls.append((env, root))
    )
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, rel: compose_file)

    context = module.build_integration_runtime_context(
        TestNamespace(
            env_file='.config/env/integration/.env.local',
            compose_file='tools/autonomy/docker-compose.integration.yml',
            profile='heavy,heavy',
            parallel_limit='2',
        ),
        root=tmp_path,
        base_env={'EXISTING': '1'},
        set_python_no_bytecode=True,
    )

    assert context.root == tmp_path
    assert context.compose_file == compose_file
    assert context.resolved_env_file == resolved_env
    assert context.profiles == ('heavy',)
    assert context.project_name == 'autonomy'
    assert context.env['PYTHONDONTWRITEBYTECODE'] == '1'
    assert context.env['COMPOSE_PARALLEL_LIMIT'] == '2'
    assert ensure_calls == [(context.env, tmp_path)]


def test_build_integration_runtime_context_skips_duckdb_when_env_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'load_runtime_env', lambda **kwargs: ({'BASE': '1'}, None))
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, rel: tmp_path / rel)
    monkeypatch.setattr(
        module,
        'ensure_duckdb_path',
        lambda env, root: (_ for _ in ()).throw(AssertionError('should not run')),
    )

    context = module.build_integration_runtime_context(
        TestNamespace(
            env_file=None,
            compose_file='tools/autonomy/docker-compose.integration.yml',
            profile='',
            parallel_limit='',
        ),
        root=tmp_path,
        base_env={'EXISTING': '1'},
        set_python_no_bytecode=False,
    )

    assert context.resolved_env_file is None
    assert context.profiles == ()
    assert 'PYTHONDONTWRITEBYTECODE' not in context.env


def test_build_integration_runtime_context_auto_sizes_parallel_limit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'available_cpu_count', lambda fallback=1: 7)
    monkeypatch.setattr(
        module,
        'load_runtime_env',
        lambda **kwargs: (dict(kwargs['base_env']), None),
    )
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, rel: tmp_path / rel)

    context = module.build_integration_runtime_context(
        TestNamespace(
            env_file=None,
            compose_file='tools/autonomy/docker-compose.integration.yml',
            profile='',
            parallel_limit='auto',
        ),
        root=tmp_path,
        base_env={},
        set_python_no_bytecode=False,
    )

    assert context.env['COMPOSE_PARALLEL_LIMIT'] == '7'

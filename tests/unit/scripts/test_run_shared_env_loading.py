"""Tests for shared runtime env loading across script entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from scripts.run import matrix_tests_runner
from scripts.run import run_data_platform_examples
from scripts.run import run_tests

# ============================================================================
# Tests
# ============================================================================


def test_matrix_prepare_base_env_uses_shared_runtime_loader(monkeypatch, tmp_path):
    monkeypatch.setenv('FROM_PROCESS', '1')
    captured = {}
    emitted = []

    def _fake_load_runtime_env(  # noqa: ANN001
        *,
        root,
        base_env,
        env_file,
        no_env_file,
        default_env_file,
        require_existing_env_file,
        resolver,
    ):
        captured['root'] = root
        captured['base_env_value'] = base_env['FROM_PROCESS']
        captured['env_file'] = env_file
        captured['no_env_file'] = no_env_file
        captured['default_env_file'] = default_env_file
        captured['require_existing_env_file'] = require_existing_env_file
        captured['resolver'] = resolver
        return ({'FROM_PROCESS': '1', 'FROM_FILE': '2'}, tmp_path / '.env.integration.local')

    monkeypatch.setattr(matrix_tests_runner, 'load_runtime_env', _fake_load_runtime_env)

    env = matrix_tests_runner._prepare_base_env(  # noqa: SLF001
        SimpleNamespace(
            env_file='.config/env/integration/.env.integration.local',
            no_env_file=False,
            verbose_output=True,
        ),
        tmp_path,
        SimpleNamespace(emit=emitted.append, evidence_dir=tmp_path),
    )

    assert env['FROM_PROCESS'] == '1'
    assert env['FROM_FILE'] == '2'
    assert env['PYTHONDONTWRITEBYTECODE'] == '1'
    assert captured['root'] == tmp_path
    assert captured['env_file'] == '.config/env/integration/.env.integration.local'
    assert captured['no_env_file'] is False
    assert captured['default_env_file'] == INTEGRATION_ENV_LOCAL_REL
    assert captured['require_existing_env_file'] is True
    assert captured['resolver'] is matrix_tests_runner.resolve_env_file_layers
    assert emitted == ['E2E env loaded from {0}'.format(tmp_path / '.env.integration.local')]


def test_run_tests_load_runtime_env_uses_shared_runtime_loader(monkeypatch, tmp_path):
    captured = {}
    emitted = []
    duckdb_calls = []

    def _fake_load_runtime_env(  # noqa: ANN001
        *,
        root,
        base_env,
        env_file,
        no_env_file,
        default_env_file,
        require_existing_env_file,
        resolver,
    ):
        captured['root'] = root
        captured['base_env'] = dict(base_env)
        captured['env_file'] = env_file
        captured['no_env_file'] = no_env_file
        captured['default_env_file'] = default_env_file
        captured['require_existing_env_file'] = require_existing_env_file
        captured['resolver'] = resolver
        return (
            {
                'PYTHONPATH': 'repo-path',
                'DI_EFFECT_IT_DUCKDB_PATH': 'var/tmp/tests.duckdb',
            },
            tmp_path / '.env.integration.local',
        )

    monkeypatch.setattr(run_tests, 'load_runtime_env', _fake_load_runtime_env)
    monkeypatch.setattr(
        run_tests,
        'ensure_duckdb_path',
        lambda env, root: duckdb_calls.append((dict(env), root)),
    )

    env = {'PYTHONPATH': 'repo-path'}
    run_tests._load_runtime_env(  # noqa: SLF001
        SimpleNamespace(
            env_file='.config/env/integration/.env.integration.local',
            no_env_file=False,
            verbose_output=True,
        ),
        tmp_path,
        env,
        SimpleNamespace(emit=emitted.append, evidence_dir=tmp_path),
    )

    assert env['PYTHONPATH'] == 'repo-path'
    assert env['DI_EFFECT_IT_DUCKDB_PATH'] == 'var/tmp/tests.duckdb'
    assert captured['root'] == tmp_path
    assert captured['env_file'] == '.config/env/integration/.env.integration.local'
    assert captured['no_env_file'] is False
    assert captured['default_env_file'] == INTEGRATION_ENV_LOCAL_REL
    assert captured['require_existing_env_file'] is True
    assert captured['resolver'] is run_tests.resolve_env_file_layers
    assert duckdb_calls == [
        ({'PYTHONPATH': 'repo-path', 'DI_EFFECT_IT_DUCKDB_PATH': 'var/tmp/tests.duckdb'}, tmp_path)
    ]
    assert emitted == ['E2E env loaded from {0}'.format(tmp_path / '.env.integration.local')]


def test_data_platform_examples_prepare_e2e_env_uses_shared_runtime_loader(monkeypatch, tmp_path):
    captured = {}
    waited = []

    def _fake_load_runtime_env(  # noqa: ANN001
        *,
        root,
        base_env,
        env_file,
        default_env_file,
        require_existing_env_file,
        resolver,
    ):
        captured['root'] = root
        captured['base_env'] = dict(base_env)
        captured['env_file'] = env_file
        captured['default_env_file'] = default_env_file
        captured['require_existing_env_file'] = require_existing_env_file
        captured['resolver'] = resolver
        return (
            {
                'PYTHONPATH': 'repo-path',
                'DI_EFFECT_IT_DOLPHINDB_URL': 'http://localhost:8848',
            },
            tmp_path / '.env.integration.local',
        )

    monkeypatch.setattr(run_data_platform_examples, 'load_runtime_env', _fake_load_runtime_env)
    monkeypatch.setattr(
        run_data_platform_examples,
        '_wait_for_dolphindb',
        lambda env: waited.append(dict(env)),
    )

    env = {'PYTHONPATH': 'repo-path'}
    resolved = run_data_platform_examples._prepare_e2e_env(  # noqa: SLF001
        tmp_path,
        SimpleNamespace(env_file='.config/env/integration/.env.integration.local'),
        env,
        SimpleNamespace(evidence_dir=tmp_path, log_handle=None),
    )

    assert resolved == tmp_path / '.env.integration.local'
    assert env['DI_EFFECT_IT_DOLPHINDB_URL'] == 'http://localhost:8848'
    assert env['DI_EFFECT_E2E_USE_DOLPHINDB'] == '1'
    assert waited == [
        {
            'PYTHONPATH': 'repo-path',
            'DI_EFFECT_IT_DOLPHINDB_URL': 'http://localhost:8848',
            'DI_EFFECT_E2E_USE_DOLPHINDB': '1',
        }
    ]
    assert captured['root'] == tmp_path
    assert captured['env_file'] == '.config/env/integration/.env.integration.local'
    assert captured['default_env_file'] == INTEGRATION_ENV_LOCAL_REL
    assert captured['require_existing_env_file'] is True
    assert captured['resolver'] is run_data_platform_examples.resolve_env_file_layers

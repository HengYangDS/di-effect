"""Tests for remaining small-surface command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.benchmarks import baseline
from scripts.benchmarks import compare
from scripts.env import bootstrap_env
from scripts.lint import check_doc_links
from scripts.ops import airflow_ops
from scripts.ops import capture_rollout_checkpoint
from tools.data_map.scripts import run_local
from tools.dolphinscheduler.flows import quant_daily_export

# ============================================================================
# Test Data
# ============================================================================

RUN_CASES = (
    (
        capture_rollout_checkpoint,
        {
            'stage': 'provider_readiness',
            'next_action': 'stabilize providers',
            'status': 'green',
            'checkpoint_id': '',
            'owner': 'repoos',
            'branch': 'task/kernel-convergence',
            'in_progress': ['task-1'],
            'blocked': ['task-2'],
            'work_item': ['task-1', 'task-2'],
            'spec_ref': ['openspec/specs/provider-boundaries/spec.md'],
            'evidence_ref': ['var/evidence/check.log'],
            'recovery_command': ['python -m scripts.run.run_tests'],
            'handoff_last_step': 'validated providers',
            'handoff_rollback_hint': 'revert if provider probe fails',
            'write_handoff': False,
            'output_root': 'var/evidence/rollout',
        },
        {
            'stage': 'provider_readiness',
            'next_action': 'stabilize providers',
            'status': 'green',
            'write_handoff': False,
            'output_root': 'var/evidence/rollout',
        },
    ),
    (
        airflow_ops,
        {
            'action': 'pause',
            'dag_id': 'quant_daily',
            'compose_file': 'docker-compose.yml',
            'db_path': 'var/tools/airflow/airflow.db',
            'db_url': '',
            'logs_dir': 'var/tools/airflow/logs',
            'states': 'failed,queued',
            'run_id': '',
            'logical_date': '',
            'conf': '',
            'replace': False,
            'wait': False,
            'wait_states': 'success,failed',
            'wait_timeout': '900',
            'wait_interval': '5',
            'check_artifacts': False,
            'artifacts_dir': 'var/artifacts/airflow',
            'artifacts_files': '',
            'artifacts_mode': 'all',
            'dry_run': True,
            'skip_runs': False,
            'skip_logs': False,
        },
        {
            'action': 'pause',
            'dag_id': 'quant_daily',
            'dry_run': True,
        },
    ),
    (
        bootstrap_env,
        {
            'tool': 'uv',
            'python': 'python3.12',
            'venv_dir': 'var/venvs/dev',
            'poetry_dir': 'var/venvs/poetry-dev',
            'apply': True,
        },
        {
            'tool': 'uv',
            'python': 'python3.12',
            'venv_dir': 'var/venvs/dev',
            'poetry_dir': 'var/venvs/poetry-dev',
            'apply': True,
        },
    ),
    (
        run_local,
        {
            'datasets': 'prices,positions',
            'health_template': 'config/health_template.json',
            'health_out': 'var/tools/data_map/health_overrides.json',
            'out_dir': 'var/tools/data_map',
            'skip_overrides': True,
            'skip_snapshot': False,
            'serve': False,
            'host': '127.0.0.1',
            'port': 8100,
            'reload': True,
            'data_map_path': 'var/tools/data_map/data_map.json',
        },
        {
            'datasets': 'prices,positions',
            'skip_overrides': True,
            'host': '127.0.0.1',
            'port': 8100,
            'reload': True,
        },
    ),
    (
        quant_daily_export,
        {
            'trade_date': '2026-01-02',
            'output': 'var/artifacts/dolphinscheduler/payload.json',
            'base_url': 'http://localhost:12345',
            'project_code': 'proj-code',
            'token': 'token',
        },
        {
            'trade_date': '2026-01-02',
            'output': 'var/artifacts/dolphinscheduler/payload.json',
            'base_url': 'http://localhost:12345',
            'project_code': 'proj-code',
            'token': 'token',
        },
    ),
)

SMALL_SURFACE_PATHS = (
    Path('scripts/ops'),
    Path('scripts/benchmarks'),
    Path('scripts/env'),
    Path('scripts/lint'),
    Path('tools/data_map/scripts'),
    Path('tools/dolphinscheduler/flows'),
    Path('packages/di-effect-cli/src/di_effect_cli/agents/cli.py'),
)


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))

<<<<<<< HEAD
# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields'), RUN_CASES)
def test_small_surface_run_prepares_cli_args_before_dispatch_residual(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
        }
        return SimpleNamespace(**payload)

    def _fake_run(args):
        calls['run_args'] = args
        return 19

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='command.kernel',
        log_json=True,
        **run_kwargs,
    )

    assert code == 19
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'tooling.toml'
    assert calls['prepare_kwargs']['config_section'] == 'command.kernel'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
        assert getattr(calls['run_args'], field) == value


@pytest.mark.parametrize('module', [baseline, compare])
def test_benchmark_callbacks_prepare_cli_args_residual(monkeypatch, module) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace()

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)

    module._apply_config(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.benchmarks',
        log_json=True,
    )

    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'scripts.benchmarks',
        'log_json': True,
        'script_path': Path(module.__file__),
    }


def test_check_doc_links_run_prepares_cli_args_before_scan_residual(
    monkeypatch,
    tmp_path: Path,
) -> None:
    calls = {}
    checker_calls = {}
    ctx = SimpleNamespace()
    scan_root = tmp_path / 'docs'
    scan_root.mkdir()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
||||||| cdf0a5b61
=======

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields'), RUN_CASES)
def test_small_surface_run_prepares_cli_args_before_dispatch_residual(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key
            not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
        }
        return SimpleNamespace(**payload)

    def _fake_run(args):
        calls['run_args'] = args
        return 19

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='command.kernel',
        log_json=True,
        **run_kwargs,
    )

    assert code == 19
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'tooling.toml'
    assert calls['prepare_kwargs']['config_section'] == 'command.kernel'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
        assert getattr(calls['run_args'], field) == value


@pytest.mark.parametrize('module', [baseline, compare])
def test_benchmark_callbacks_prepare_cli_args_residual(monkeypatch, module) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace()

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)

    module._apply_config(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.benchmarks',
        log_json=True,
    )

    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'scripts.benchmarks',
        'log_json': True,
        'script_path': Path(module.__file__),
    }


def test_check_doc_links_run_prepares_cli_args_before_scan_residual(
    monkeypatch,
    tmp_path: Path,
) -> None:
    calls = {}
    checker_calls = {}
    ctx = SimpleNamespace()
    scan_root = tmp_path / 'docs'
    scan_root.mkdir()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key
            not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
>>>>>>> dev
        }
        return SimpleNamespace(**payload)

    class _FakeChecker:
        def check_all(self, *, jobs=0):
            checker_calls['jobs'] = jobs
            return True

        def print_report(self):
            checker_calls['printed'] = True

    monkeypatch.setattr(check_doc_links, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(check_doc_links, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_links, '_resolve_scan_root', lambda *_args, **_kwargs: scan_root)
    monkeypatch.setattr(check_doc_links, '_LinkChecker', lambda **_kwargs: _FakeChecker())

    code = check_doc_links.run(
        ctx=ctx,
        paths=[],
        root=Path('docs'),
        jobs=3,
        changed_only=False,
        base='origin/dev',
        head='HEAD',
        config_path='tooling.toml',
        config_section='scripts.lint',
        log_json=True,
    )

    assert code == 0
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(check_doc_links.__file__)
    assert calls['prepare_kwargs']['paths'] == []
    assert calls['prepare_kwargs']['root'] == Path('docs')
    assert calls['prepare_kwargs']['jobs'] == 3
    assert checker_calls == {'jobs': 3, 'printed': True}


def test_small_surface_paths_do_not_use_retired_entrypoint_residual() -> None:
    root = Path(__file__).resolve().parents[3]
    offenders = []
    token = _retired_entrypoint_token()

    for rel_path in SMALL_SURFACE_PATHS:
        target = root / rel_path
        if target.is_dir():
            for path in sorted(target.rglob('*.py')):
                if token in path.read_text(encoding='utf-8'):
                    offenders.append(path.relative_to(root).as_posix())
            continue
        if token in target.read_text(encoding='utf-8'):
            offenders.append(rel_path.as_posix())

    assert offenders == []

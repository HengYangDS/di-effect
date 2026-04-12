"""Tests for sync command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.sync import sync_ci_templates
from scripts.sync import sync_cli_inventory
from scripts.sync import sync_format_selection_guide
from scripts.sync import sync_ide_settings
from scripts.sync import sync_local_mcp_config
from scripts.sync import sync_mcp_examples
from scripts.sync import sync_mcp_pkgdata
from scripts.sync import sync_package_build_targets
from scripts.sync import sync_package_metadata
from scripts.sync import sync_package_metadata_policy
from scripts.sync import sync_tooling_lists
from scripts.sync import update_design_doc_counts

# ============================================================================
# Test Data
# ============================================================================

SYNC_RUN_CASES = (
    (
        sync_local_mcp_config,
        {
            'check': True,
            'target': '.ai/mcp/mcp.json',
            'profile': 'gitlab',
            'python_cmd': 'python3',
            'mcp_python': './.venv/bin/python',
            'ensure_venv_flag': True,
            'shared_config': 'tools/mcp/mcp.shared.example.json',
            'skip_shared': True,
        },
        {
            'check': True,
            'target': '.ai/mcp/mcp.json',
            'profile': 'gitlab',
            'python_cmd': 'python3',
            'mcp_python': './.venv/bin/python',
            'ensure_venv_flag': True,
            'shared_config': 'tools/mcp/mcp.shared.example.json',
            'skip_shared': True,
        },
    ),
    (sync_mcp_pkgdata, {'check': True}, {'check': True}),
    (sync_mcp_examples, {'check': True}, {'check': True}),
    (
        sync_ide_settings,
        {
            'check': True,
            'ide_dir': '.idea',
            'sdk_name': 'Python 3.12',
            'ruff_mode': 'local',
            'ruff_path': './.venv/bin/ruff',
            'mypy_path': './.venv/bin/mypy',
            'run_on_save': True,
        },
        {
            'check': True,
            'ide_dir': '.idea',
            'sdk_name': 'Python 3.12',
            'ruff_mode': 'local',
            'ruff_path': './.venv/bin/ruff',
            'mypy_path': './.venv/bin/mypy',
            'run_on_save': True,
        },
    ),
    (sync_package_build_targets, {'check': True}, {'check': True}),
    (sync_package_metadata, {'check': True}, {'check': True}),
    (sync_tooling_lists, {'check': True}, {'check': True}),
    (
        sync_ci_templates,
        {
            'target': 'github',
            'check': True,
            'force': True,
            'require_present': True,
        },
        {
            'target': 'github',
            'check': True,
            'force': True,
            'require_present': True,
        },
    ),
    (
        sync_cli_inventory,
        {
            'check': True,
            'cache': False,
            'cache_path': 'var/cache/cli_inventory.json',
        },
        {
            'check': True,
            'cache': False,
            'cache_path': 'var/cache/cli_inventory.json',
        },
    ),
    (
        sync_package_metadata_policy,
        {
            'paths': ['packages/di-effect-core/pyproject.toml'],
            'check': True,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        {
            'paths': ['packages/di-effect-core/pyproject.toml'],
            'check': True,
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
    ),
    (update_design_doc_counts, {'check': True}, {'check': True}),
    (sync_format_selection_guide, {'check': True}, {'check': True}),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields'), SYNC_RUN_CASES)
def test_run_prepares_cli_args_before_dispatch(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = kwargs
        payload = {
            key: value
            for key, value in kwargs.items()
            if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
        }
        return SimpleNamespace(**payload)

    def _fake_run(args):
        calls['run_args'] = args
        return 17

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.sync',
        log_json=True,
        **run_kwargs,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.sync'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    for field, value in expected_fields.items():
        assert getattr(calls['run_args'], field) == value


@pytest.mark.parametrize(
    'module',
    tuple(case[0] for case in SYNC_RUN_CASES),
)
def test_main_delegates_to_run_app(monkeypatch, module) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9

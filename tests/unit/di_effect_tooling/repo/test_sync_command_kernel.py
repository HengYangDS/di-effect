"""Tests for sync command-kernel modules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import pytest

import di_effect_tooling.mcp.runtime.configuration.projections.examples as sync_mcp_examples
import di_effect_tooling.mcp.runtime.configuration.projections.local_clients as sync_local_mcp_config
import di_effect_tooling.mcp.runtime.configuration.projections.pkgdata as sync_mcp_pkgdata
import di_effect_tooling.repo.ci.cli.templates as sync_ci_templates
import di_effect_tooling.repo.docs.governance.cli.runbook_inventory as sync_cli_inventory
import di_effect_tooling.repo.docs.governance.sync.design_doc_counts as update_design_doc_counts
import di_effect_tooling.repo.docs.governance.sync.format_selection_guide as sync_format_selection_guide
import di_effect_tooling.repo.package.metadata.build.sync_targets as sync_package_build_targets
import di_effect_tooling.repo.package.metadata.consistency.sync_metadata as sync_package_metadata
import di_effect_tooling.repo.package.metadata.consistency.sync_policy as sync_package_metadata_policy
import di_effect_tooling.repo.tool_stack.sync.lists as sync_tooling_lists
from tests._namespace import TestNamespace
from tests._tooling_command_kernel_support import assert_main_delegates_to_run_app
from tests._tooling_command_kernel_support import assert_run_passes_explicit_runner
from tests._tooling_command_kernel_support import assert_run_prepares_cli_args_before_dispatch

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
        '_run',
    ),
    (sync_mcp_pkgdata, {'check': True}, {'check': True}, '_run'),
    (sync_mcp_examples, {'check': True}, {'check': True}, '_run'),
    (sync_package_build_targets, {'check': True}, {'check': True}, '_run'),
    (sync_package_metadata, {'check': True}, {'check': True}, '_run'),
    (sync_tooling_lists, {'check': True}, {'check': True}, '_run'),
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
        None,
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
        None,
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
        '_run',
    ),
    (update_design_doc_counts, {'check': True}, {'check': True}, '_run'),
    (sync_format_selection_guide, {'check': True}, {'check': True}, '_run'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _assert_build_check_command_passes_explicit_runner(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    *,
    run_kwargs: dict,
    expected_fields: dict,
    runner_attr: str,
) -> None:
    calls = {}
    ctx = TestNamespace(args=[])
    expected_runner = getattr(module, runner_attr)

    def _fake_dispatch_prepared_command(**kwargs: object) -> int:
        calls['kwargs'] = dict(kwargs)
        return 17

    monkeypatch.setitem(
        module.run.__globals__, '_dispatch_prepared_command', _fake_dispatch_prepared_command
    )

    code = module.run(
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        **dict(run_kwargs),
    )

    assert code == 17
    assert calls['kwargs']['ctx'] is ctx
    assert calls['kwargs']['config_path'] == 'config.toml'
    assert calls['kwargs']['config_section'] == 'tools.run'
    assert calls['kwargs']['log_json'] is True
    assert calls['kwargs']['script_path'] == Path(module.__file__)
    assert calls['kwargs']['prepare_kwargs'] == dict(expected_fields)
    assert calls['kwargs']['runner'] is expected_runner


# ============================================================================
# Tests
# ============================================================================


def test_repo_local_mcp_projection_provenance_uses_portable_paths(tmp_path: Path) -> None:
    target_path = tmp_path / '.ai' / 'mcp' / 'mcp.json'

    payload = sync_local_mcp_config._projection_provenance(  # noqa: SLF001
        root=tmp_path,
        client='ai',
        target_name='repo-local-ai',
        target_path=target_path,
        profile='agentic-memory',
        checkout={'branch': 'task/demo', 'head_sha': 'abc123'},
    )

    assert payload['repo_root'] == '${DI_EFFECT_REPO_ROOT}'
    assert payload['target_path'] == '${DI_EFFECT_REPO_ROOT}/.ai/mcp/mcp.json'
    assert payload['relative_path'] == '.ai/mcp/mcp.json'


def test_repo_local_config_paths_resolves_targets_without_rendering(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def _unexpected_render(**_kwargs: object) -> dict:
        raise AssertionError('repo_local_config_paths must not render MCP payloads')

    monkeypatch.setattr(sync_local_mcp_config, 'render_local_payload', _unexpected_render)

    paths = sync_local_mcp_config.repo_local_config_paths(
        root=tmp_path,
        raw_targets=['.ai/mcp/mcp.json', '.ai/mcp/mcp.json', '.junie/mcp.json'],
    )

    assert paths == (
        (tmp_path / '.ai' / 'mcp' / 'mcp.json').resolve(),
        (tmp_path / '.junie' / 'mcp.json').resolve(),
    )


def test_repo_local_mcp_config_paths_resolve_without_rendering(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        sync_local_mcp_config.client_host,
        'repo_local_client_specs',
        lambda root: (
            {
                'config_path': root / '.ai' / 'mcp' / 'mcp.json',
                'key': 'ai',
                'target_name': 'repo-local-ai',
            },
        ),
    )

    paths = sync_local_mcp_config.repo_local_config_paths(root=tmp_path)

    assert paths == ((tmp_path / '.ai' / 'mcp' / 'mcp.json').resolve(),)


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields', 'runner_attr'), SYNC_RUN_CASES)
def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    run_kwargs: dict,
    expected_fields: dict,
    runner_attr: Optional[str],
) -> None:
    if runner_attr is not None:
        if not hasattr(module, 'run_prepared_command') and not hasattr(
            module, 'run_local_prepared_command'
        ):
            _assert_build_check_command_passes_explicit_runner(
                monkeypatch,
                module,
                run_kwargs=run_kwargs,
                expected_fields=expected_fields,
                runner_attr=runner_attr,
            )
            return
        assert_run_passes_explicit_runner(
            monkeypatch,
            module,
            run_kwargs=run_kwargs,
            expected_fields=expected_fields,
            runner_attr=runner_attr,
        )
        return

    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
    )


@pytest.mark.parametrize(
    'module',
    tuple(case[0] for case in SYNC_RUN_CASES),
)
def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch, module: object) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

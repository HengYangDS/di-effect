"""Tests for package-owned DocOS CLI entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.artifacts.control as artifacts_control
import di_effect_tooling.docs.artifacts.toctree as docs_toctree
import di_effect_tooling.docs.docos.checks.cli.impact as impact_cli
import di_effect_tooling.docs.docos.registry.cli.create as registry_create_cli
import di_effect_tooling.docs.docos.registry.cli.sync as registry_sync_cli
import di_effect_tooling.docs.docos.reporting.cli.deprecated as deprecated_cli
import di_effect_tooling.docs.docos.reporting.cli.health as health_cli
import di_effect_tooling.docs.docos.reporting.cli.stale as stale_cli
from tests._factories import capture_run_local_prepared_command
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _assert_command_dispatches(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    *,
    command_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = TestNamespace()

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls),
    )

    code = module.command(
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        **dict(command_kwargs),
    )

    assert code == 17
    assert calls['command_locals']['ctx'] is ctx
    assert calls['command_locals']['config_path'] == 'config.toml'
    assert calls['command_locals']['config_section'] == 'tools.run'
    assert calls['command_locals']['log_json'] is True
    for field, value in expected_fields.items():
        assert calls['command_locals'][field] == value
    assert calls['kwargs']['runner'] is module.run
    assert calls['kwargs']['script_path'] == Path(module.__file__).resolve()


# ============================================================================
# Tests
# ============================================================================


def test_control_command_dispatches_through_local_prepared_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    ctx = TestNamespace()

    monkeypatch.setattr(
        artifacts_control,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls, return_code=0),
    )

    code = artifacts_control.command(
        ctx=ctx,
        root=Path('workspace'),
        check=True,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert code == 0
    assert calls['command_locals']['ctx'] is ctx
    assert calls['command_locals']['root'] == Path('workspace')
    assert calls['command_locals']['check'] is True
    assert calls['kwargs']['runner'] is artifacts_control.run
    assert calls['kwargs']['script_path'] == Path(artifacts_control.__file__).resolve()


def test_control_command_raises_typer_exit_for_nonzero_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        artifacts_control, 'run_local_prepared_command', lambda *_args, **_kwargs: 7
    )

    with pytest.raises(artifacts_control.typer.Exit) as exc_info:
        artifacts_control.command(
            ctx=TestNamespace(),
            root=Path('workspace'),
            check=True,
            config_path=None,
            config_section=None,
            log_json=False,
        )

    assert exc_info.value.exit_code == 7


@pytest.mark.parametrize(
    ('module', 'command_kwargs', 'expected_fields'),
    [
        (
            docs_toctree,
            {
                'catalog': 'docs/_meta/catalog.json',
                'output': 'docs/_generated/all_docs.rst',
            },
            {
                'catalog': 'docs/_meta/catalog.json',
                'output': 'docs/_generated/all_docs.rst',
            },
        ),
        (
            impact_cli,
            {'changes_dir': 'openspec/changes'},
            {'changes_dir': 'openspec/changes'},
        ),
        (
            registry_create_cli,
            {
                'title': 'Kernel Convergence',
                'domain': 'GUIDE',
                'doc_type': 'guide',
                'owner': 'repoos',
                'status': 'Draft',
                'rel_path': 'guides/reference/kernel-convergence.md',
                'ssot_root': 'docs',
                'taxonomy': 'docs/_meta/taxonomy.toml',
                'registry': 'docs/_meta/registry.toml',
                'dry_run': True,
                'force': True,
            },
            {
                'title': 'Kernel Convergence',
                'domain': 'GUIDE',
                'doc_type': 'guide',
                'owner': 'repoos',
                'status': 'Draft',
                'rel_path': 'guides/reference/kernel-convergence.md',
                'ssot_root': 'docs',
                'taxonomy': 'docs/_meta/taxonomy.toml',
                'registry': 'docs/_meta/registry.toml',
                'dry_run': True,
                'force': True,
            },
        ),
        (
            registry_sync_cli,
            {
                'paths': [Path('docs/guides/reference/README.md')],
                'ssot_root': 'docs',
                'taxonomy': 'docs/_meta/taxonomy.toml',
                'registry': 'docs/_meta/registry.toml',
                'registry_md': 'docs/operations/registry-guide.md',
                'redirects': 'docs/_meta/redirects.toml',
                'source': 'filesystem',
                'prune': True,
                'check': True,
            },
            {
                'paths': [Path('docs/guides/reference/README.md')],
                'ssot_root': 'docs',
                'taxonomy': 'docs/_meta/taxonomy.toml',
                'registry': 'docs/_meta/registry.toml',
                'registry_md': 'docs/operations/registry-guide.md',
                'redirects': 'docs/_meta/redirects.toml',
                'source': 'filesystem',
                'prune': True,
                'check': True,
            },
        ),
        (
            health_cli,
            {
                'catalog': 'docs/_meta/catalog.json',
                'manifest': 'docs/_meta/agent_manifest.json',
                'output': 'var/reports/health.md',
            },
            {
                'catalog': 'docs/_meta/catalog.json',
                'manifest': 'docs/_meta/agent_manifest.json',
                'output': 'var/reports/health.md',
            },
        ),
        (
            deprecated_cli,
            {
                'catalog': 'docs/_meta/catalog.json',
                'output': 'var/reports/deprecated.md',
                'threshold': 180,
            },
            {
                'catalog': 'docs/_meta/catalog.json',
                'output': 'var/reports/deprecated.md',
                'threshold': 180,
            },
        ),
        (
            stale_cli,
            {
                'catalog': 'docs/_meta/catalog.json',
                'ownership': 'docs/_meta/ownership.toml',
                'output': 'var/reports/stale.md',
            },
            {
                'catalog': 'docs/_meta/catalog.json',
                'ownership': 'docs/_meta/ownership.toml',
                'output': 'var/reports/stale.md',
            },
        ),
    ],
)
def test_command_dispatches_through_local_prepared_command(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    command_kwargs: dict,
    expected_fields: dict,
) -> None:
    _assert_command_dispatches(
        monkeypatch,
        module,
        command_kwargs=command_kwargs,
        expected_fields=expected_fields,
    )


def test_registry_sync_app_defaults_to_filesystem_source(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        registry_sync_cli,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured, return_code=0),
    )

    result = CliRunner().invoke(registry_sync_cli.app, [])

    assert result.exit_code == 0
    assert captured['command_locals']['source'] == registry_sync_cli.DEFAULT_SOURCE
    assert captured['kwargs']['runner'] is registry_sync_cli.run

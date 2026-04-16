"""Tests for scripts.generate.resource_tool CLI delegation."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from typer.testing import CliRunner

from scripts.generate import resource_tool

# ============================================================================
# Config
# ============================================================================

RUNNER = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_lock_command_uses_public_registry_entrypoint(monkeypatch):
    captured = {}

    def _fake_run_registry(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(
        resource_tool,
        'prepare_cli_args',
        lambda _ctx, **kwargs: SimpleNamespace(**kwargs),
    )
    monkeypatch.setattr(resource_tool.registry_tool, '_run', _fake_run_registry)

    result = RUNNER.invoke(resource_tool.app, ['lock'])

    assert result.exit_code == 0
    args = captured['args']
    assert args.check is False
    assert args.packs_root == str(resource_tool.registry_tool.DEFAULT_PACKS_ROOT)
    assert args.registry == str(resource_tool.registry_tool.DEFAULT_REGISTRY_PATH)
    assert args.lock == str(resource_tool.registry_tool.DEFAULT_LOCK_PATH)
    assert args.release == resource_tool.registry_tool.DEFAULT_RELEASE


def test_check_command_uses_public_registry_entrypoint(monkeypatch):
    captured = {}

    def _fake_run_registry(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(
        resource_tool,
        'prepare_cli_args',
        lambda _ctx, **kwargs: SimpleNamespace(**kwargs),
    )
    monkeypatch.setattr(resource_tool.registry_tool, '_run', _fake_run_registry)

    result = RUNNER.invoke(resource_tool.app, ['check'])

    assert result.exit_code == 0
    assert captured['args'].check is True


def test_add_command_uses_public_resource_management_entrypoint(monkeypatch):
    captured = {}

    def _fake_run_add(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(
        resource_tool,
        'prepare_cli_args',
        lambda _ctx, **kwargs: SimpleNamespace(**kwargs),
    )
    monkeypatch.setattr(resource_tool, 'run_resource_add', _fake_run_add)

    result = RUNNER.invoke(
        resource_tool.app,
        [
            'add',
            '--name',
            'demo',
            '--pack',
            'examples',
            '--scope',
            'examples',
            '--packs-root',
            'packs',
            '--registry',
            'resources/registry/resources.json',
            '--lock',
            'resources/locks/release.lock.json',
            '--release',
            'local',
        ],
    )

    assert result.exit_code == 0
    args = captured['args']
    assert args.packs_root == 'packs'
    assert args.registry == 'resources/registry/resources.json'
    assert args.lock == 'resources/locks/release.lock.json'
    assert args.release == 'local'
    assert args.name == 'demo'
    assert args.pack == 'examples'
    assert args.scope == 'examples'
    assert args.no_lock is False


def test_health_command_uses_public_health_entrypoint(monkeypatch):
    captured = {}

    def _fake_run_health(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(
        resource_tool,
        'prepare_cli_args',
        lambda _ctx, **kwargs: SimpleNamespace(**kwargs),
    )
    monkeypatch.setattr(resource_tool, 'run_resource_health', _fake_run_health)

    result = RUNNER.invoke(resource_tool.app, ['health'])

    assert result.exit_code == 0
    assert captured['args'].packs_root == str(resource_tool.registry_tool.DEFAULT_PACKS_ROOT)

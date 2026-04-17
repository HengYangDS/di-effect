"""Tests for doctor command wrappers."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path

from typer.testing import CliRunner

import di_effect_cli.doctor.app as doctor_app
import di_effect_cli.doctor.commands.bootstrap_commands as bootstrap_commands
import di_effect_cli.doctor.commands.graph as graph_command
import di_effect_cli.doctor.scaffold as scaffold
import di_effect_cli.doctor.scripts as scripts
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_management import HostEnvStatus
from tests._json import parse_json_mapping_text

ANSI_ESCAPE_RE = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')

# ============================================================================
# Tests
# ============================================================================


def _plain(text: str) -> str:
    return ANSI_ESCAPE_RE.sub('', text)


def _host_env_status(root: Path) -> HostEnvStatus:
    contract = HostEnvContract(
        root=root,
        policy_path=root / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=root / '.config' / 'tooling' / 'conda' / 'environment.yml',
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )
    return HostEnvStatus(
        contract=contract,
        manager='conda',
        ready=True,
        env_exists=True,
        python_path='/envs/di-effect/bin/python',
        python_version='3.12.8',
        requirements_path=str(root / '.config' / 'requirements' / 'requirements-dev.lock'),
        requirements_synced=True,
        sync_proof_path=str(root / '.state' / 'host-env' / 'dev.json'),
        requirements_hash='abc123',
        issues=(),
    )


def _clear_test_env(monkeypatch):
    for key in list(os.environ):
        if key.startswith('DI_EFFECT_TEST_'):
            monkeypatch.delenv(key, raising=False)


def test_config_command_mutually_exclusive():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--script', 'foo.py', '--env-prefix', 'BAR_'],
    )
    assert result.exit_code != 0
    assert 'mutually exclusive' in _plain(result.output)


def test_doctor_env_python_ensure_uses_lightweight_helper(monkeypatch, tmp_path):
    import di_effect_tooling.repo.env_contract as env_contract_module
    import di_effect_tooling.repo.env_management as env_management_module

    app = doctor_app.build_app()
    status = _host_env_status(tmp_path)
    calls = {'apply_called': False}

    monkeypatch.setattr(bootstrap_commands, 'prepare_cli_args', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        env_contract_module, 'resolve_repo_root', lambda *_args, **_kwargs: tmp_path
    )

    def _fake_ensure(root, manager_override=''):
        calls['root'] = root
        calls['manager_override'] = manager_override
        return status

    def _unexpected_apply(*_args, **_kwargs):
        calls['apply_called'] = True
        raise AssertionError('doctor env python --ensure must not call apply_host_env')

    monkeypatch.setattr(env_management_module, 'ensure_host_env_python', _fake_ensure)
    monkeypatch.setattr(env_management_module, 'apply_host_env', _unexpected_apply)

    result = CliRunner().invoke(
        app,
        ['env', 'python', '--repo-root', str(tmp_path), '--host-env-manager', 'conda', '--ensure'],
    )

    assert result.exit_code == 0
    assert result.output.strip() == '/envs/di-effect/bin/python'
    assert calls['root'] == tmp_path
    assert calls['manager_override'] == 'conda'
    assert calls['apply_called'] is False


def test_config_command_template_set_error():
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'config', '--template', '--set', 'foo=1'])
    assert result.exit_code != 0
    assert '--set is not supported' in _plain(result.output)


def test_config_command_invalid_formats():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--template-format', 'bad', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'Invalid template format' in _plain(result.output)

    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--export', '--export-format', 'bad', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'Invalid export format' in _plain(result.output)


def test_init_requires_action():
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init'])
    assert result.exit_code != 0
    assert 'Select at least one init action' in _plain(result.output)


def test_init_invalid_template_format():
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--template-format', 'bad', '--key', 'foo'])
    assert result.exit_code != 0
    assert 'Invalid template format' in _plain(result.output)


def test_init_reserved_plugin_name():
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--plugin-name', 'doctor'])
    assert result.exit_code != 0
    assert 'reserved' in _plain(result.output).lower()


def test_init_completions_dry_run(monkeypatch, tmp_path):
    app = doctor_app.build_app()
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)
    result = CliRunner().invoke(
        app,
        ['init', '--completions', '--dry-run', '--shell', 'zsh'],
    )
    assert result.exit_code == 0
    assert 'Would run:' in _plain(result.output)


def test_config_command_template_and_export_are_mutually_exclusive():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--export', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'mutually exclusive' in _plain(result.output)


def test_config_command_template_rejects_json_and_strict():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--json', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert '--json cannot be used with --template' in _plain(result.output)

    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--strict', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert '--check is not supported with --template' in _plain(result.output)


def test_config_command_export_rejects_json():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--export', '--json', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert '--json cannot be used with --export' in _plain(result.output)


def test_config_command_template_success():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--template',
            '--key',
            'alpha',
            '--template-format',
            'toml',
            '--template-output',
            '-',
        ],
    )
    assert result.exit_code == 0
    assert 'Config template generated' in _plain(result.output)


def test_config_command_export_success_and_strict_failure():
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--export',
            '--key',
            'alpha',
            '--export-format',
            'toml',
            '--export-output',
            '-',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code == 0
    assert 'alpha' in _plain(result.output)

    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--key',
            'alpha',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert 'Config check failed' in _plain(result.output)


def test_config_command_strict_no_keys(monkeypatch):
    _clear_test_env(monkeypatch)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert 'Config check failed.' in _plain(result.output)


def test_config_command_strict_success(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_TEST_ALPHA', 'ok')
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--key',
            'alpha',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code == 0
    output = _plain(result.output)
    assert 'Config Resolution' in output
    assert 'alpha' in output
    assert '"ok" (env)' in output


def test_config_command_strict_json_output(monkeypatch):
    _clear_test_env(monkeypatch)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--json',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert _plain(result.output).lstrip().startswith('{')


def test_config_command_template_requires_script_or_key():
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'config', '--template'])
    assert result.exit_code != 0
    assert 'Template requires --script or --key.' in _plain(result.output)


def test_config_command_template_load_error(tmp_path, monkeypatch):
    def _raise(_path):
        raise ValueError('boom')

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', _raise)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app, ['doctor', 'config', '--template', '--script', str(script_path)]
    )
    assert result.exit_code != 0
    assert 'boom' in _plain(result.output)


def test_config_command_template_key_subset(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one', beta: str = 'two') -> None:
        _ = (alpha, beta)

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'doctor',
            'config',
            '--template',
            '--script',
            str(script_path),
            '--key',
            'alpha',
        ],
    )
    assert result.exit_code == 0
    assert 'alpha = "one"' in _plain(result.output)
    assert 'beta = "two"' not in _plain(result.output)


def test_config_command_config_file_error(tmp_path):
    app = doctor_app.build_app()
    config_path = tmp_path / 'config.txt'
    config_path.write_text('oops', encoding='utf-8')
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--config',
            str(config_path),
            '--key',
            'alpha',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert 'Unsupported config file extension' in _plain(result.output)


def test_config_command_export_script_error(tmp_path, monkeypatch):
    def _raise(_path):
        raise ValueError('boom')

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', _raise)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--export',
            '--export-format',
            'json',
            '--script',
            str(script_path),
        ],
    )
    assert result.exit_code != 0
    assert 'boom' in _plain(result.output)


def test_init_requires_config_when_no_script(tmp_path):
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--key', 'alpha'])
    assert result.exit_code != 0
    assert '--config is required when --script is not provided.' in _plain(result.output)


def test_init_existing_config_rejected(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one') -> None:
        _ = alpha

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    config_path = tmp_path / 'config.toml'
    write_toml_mapping(config_path, {'alpha': 'x'})
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--script',
            str(script_path),
            '--config',
            str(config_path),
        ],
    )
    assert result.exit_code != 0
    assert 'Config output already exists' in _plain(result.output)


def test_init_existing_config_dry_run(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one') -> None:
        _ = alpha

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    config_path = tmp_path / 'config.toml'
    write_toml_mapping(config_path, {'alpha': 'x'})
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--script',
            str(script_path),
            '--config',
            str(config_path),
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert 'Would overwrite existing config' in _plain(result.output)


def test_init_plugin_dry_run_existing_dir(tmp_path, monkeypatch):
    plugin_dir = tmp_path / 'plugins'
    plugin_dir.mkdir()
    calls = {}

    def _fake_scaffold(path, name, *, force, dry_run):
        calls['path'] = path
        calls['name'] = name
        calls['force'] = force
        calls['dry_run'] = dry_run
        return [path / 'pyproject.toml']

    monkeypatch.setattr(scaffold, 'scaffold_plugin', _fake_scaffold)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--plugin-name',
            'demo',
            '--plugin-dir',
            str(plugin_dir),
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert 'Would overwrite existing plugin directory' in _plain(result.output)
    assert calls['force'] is True
    assert calls['dry_run'] is True


def test_init_completions_repo_root_missing(monkeypatch):
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: None)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['init', '--completions'])
    assert result.exit_code != 0
    assert 'Repo root not found' in _plain(result.output)


def test_init_completions_subprocess_failure(tmp_path, monkeypatch):
    class FakeResult:
        def __init__(self, returncode):
            self.returncode = returncode

    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)
    monkeypatch.setattr(
        'di_effect_cli.doctor.commands.init_command.subprocess.run',
        lambda *_args, **_kwargs: FakeResult(5),
    )
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['init', '--completions'])
    assert result.exit_code == 5


def test_init_script_load_error(tmp_path, monkeypatch):
    def _raise(_path):
        raise ValueError('boom')

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', _raise)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['init', '--script', str(script_path), '--config', '-'],
    )
    assert result.exit_code != 0
    assert 'boom' in _plain(result.output)


def test_init_template_requires_script_or_key(tmp_path):
    config_path = tmp_path / 'config.toml'
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--config', str(config_path)])
    assert result.exit_code != 0
    assert 'Template requires --script or --key.' in _plain(result.output)


def test_init_template_key_subset(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one', beta: str = 'two') -> None:
        _ = (alpha, beta)

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--script',
            str(script_path),
            '--config',
            '-',
            '--key',
            'alpha',
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert 'alpha = "one"' in _plain(result.output)
    assert 'beta = "two"' not in _plain(result.output)


def test_init_default_output_path_dry_run(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one') -> None:
        _ = alpha

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)
    monkeypatch.chdir(tmp_path)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['init', '--script', str(script_path), '--dry-run'])
    assert result.exit_code == 0
    assert 'Init Preview' in _plain(result.output)
    assert 'Planned' in _plain(result.output)
    assert 'var' in _plain(result.output)


def test_init_writes_config_file(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one') -> None:
        _ = alpha

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    output_path = tmp_path / 'config.toml'
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        ['init', '--script', str(script_path), '--config', str(output_path)],
    )
    assert result.exit_code == 0
    assert output_path.exists()
    assert 'Init Results' in _plain(result.output)
    assert 'Created' in _plain(result.output)


def test_init_writes_config_to_stdout(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(alpha: str = 'one') -> None:
        _ = alpha

    script_path = tmp_path / 'dummy.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        ['init', '--script', str(script_path), '--config', '-'],
    )
    assert result.exit_code == 0
    assert 'Config template generated' in _plain(result.output)


def test_init_plugin_creates_files(tmp_path):
    plugin_dir = tmp_path / 'plugin'
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['init', '--plugin-name', 'demo', '--plugin-dir', str(plugin_dir)],
    )
    assert result.exit_code == 0
    assert (plugin_dir / 'pyproject.toml').exists()
    assert 'Init Results' in _plain(result.output)
    assert 'Created' in _plain(result.output)


def test_format_command_allowlisted_json(tmp_path, monkeypatch):
    root = tmp_path
    target = root / 'resources' / 'locks' / 'format-compliance.baseline.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['path'] == 'resources/locks/format-compliance.baseline.json'
    assert payload['recommended_format'] == 'json'
    assert payload['policy_status'] == 'ok'
    assert payload['allowlist']['json_allowed'] is True


def test_format_command_strict_json_violation(tmp_path, monkeypatch):
    root = tmp_path
    target = root / 'configs' / 'extra.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json', '--strict'],
    )
    assert result.exit_code == 1
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'toml'
    assert 'JSON allowlist violation' in payload['violations'][0]


def test_format_command_yaml_violation(tmp_path, monkeypatch):
    root = tmp_path
    target = root / 'docs' / 'bad.yaml'
    target.parent.mkdir(parents=True)
    target.write_text('foo: bar\n', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'yaml'
    assert any('only allowed under' in item for item in payload['violations'])
    assert payload['next_steps'][0].startswith('Move under a tool-bound prefix')


def test_format_command_disallowed_json(tmp_path, monkeypatch):
    root = tmp_path
    target = root / '.config' / 'ci' / 'test-impact-map.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'toml'
    assert payload['violations'] == ['Use .config/ci/test-impact-map.toml instead.']
    assert payload['next_steps'][0] == 'Migrate to TOML and remove the JSON file.'


def test_format_command_schema_json_allowed(tmp_path, monkeypatch):
    root = tmp_path
    target = root / 'resources' / 'schema' / 'sample.schema.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['policy_status'] == 'ok'
    assert payload['recommended_format'] == 'json'
    assert 'schema' in payload['rationale']


def test_format_command_lock_path_recommends_json(tmp_path, monkeypatch):
    root = tmp_path
    target = root / 'configs' / 'package.lock.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'json'
    assert payload['next_steps'][0].startswith('Migrate to TOML or move under an allowlisted')


def test_format_command_test_path_recommends_json(tmp_path, monkeypatch):
    root = tmp_path
    target = root / 'tests' / 'data' / 'sample.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: root)
    monkeypatch.chdir(root)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'json'


def test_format_command_no_repo_root_defaults(monkeypatch, tmp_path):
    target = tmp_path / 'README'
    target.write_text('hello', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: None)
    monkeypatch.chdir(tmp_path)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target.name), '--json'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(_plain(result.output))
    assert payload['extension'] == ''
    assert payload['policy_status'] == 'ok'
    assert payload['recommended_format'] == 'toml'


def test_graph_command_json_output(monkeypatch):
    captured = {}

    class DummyGraph:
        def to_json(self, include_lazy=True):
            return {'lazy': include_lazy}

        def to_mermaid(self, include_lazy=True):
            return 'mermaid'

    class DummyInjector:
        dependency_graph = DummyGraph()

        def diagnostics(self):
            return {'graph_edges': {'strong': 1, 'lazy': 2, 'total': 3}}

    monkeypatch.setattr(
        graph_command.scripts, 'load_injector', lambda _factory=None: DummyInjector()
    )
    monkeypatch.setattr(
        graph_command, 'emit_json', lambda payload: captured.setdefault('payload', payload)
    )
    monkeypatch.setattr(
        graph_command, 'rich_print', lambda _message: captured.setdefault('printed', True)
    )

    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--json'])
    assert result.exit_code == 0
    assert captured['payload']['graph_edges']['total'] == 3
    assert 'printed' not in captured


def test_graph_command_edges_summary_and_exports(monkeypatch):
    calls = {'print': [], 'output': []}

    class DummyGraph:
        def to_json(self, include_lazy=True):
            return 'json:{0}'.format(include_lazy)

        def to_mermaid(self, include_lazy=True):
            return 'mermaid:{0}'.format(include_lazy)

    class DummyInjector:
        dependency_graph = DummyGraph()

        def diagnostics(self):
            return {'graph_edges': {'strong': 2, 'lazy': 1, 'total': 3}}

    monkeypatch.setattr(
        graph_command.scripts, 'load_injector', lambda _factory=None: DummyInjector()
    )

    def _record_print(message):
        calls['print'].append(message)

    monkeypatch.setattr(graph_command.formatters, 'format_diagnostics', lambda _diag: 'DIAG')
    monkeypatch.setattr(graph_command, 'rich_print', _record_print)
    monkeypatch.setattr(
        graph_command.output_writers,
        'write_output',
        lambda path, payload: calls['output'].append((path, payload)),
    )

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'graph',
            '--edges-summary',
            '--graph-json',
            '-',
            '--graph-mermaid',
            '-',
            '--strong-only',
        ],
    )
    assert result.exit_code == 0
    assert calls['print'][0] == 'DIAG'
    assert 'Edge Summary' in calls['print'][1]
    assert 'Strong' in calls['print'][1]
    assert '2' in calls['print'][1]
    assert calls['output'] == [('-', 'json:False'), ('-', 'mermaid:False')]


def test_graph_command_edges_summary_defaults(monkeypatch):
    calls = []

    class DummyInjector:
        dependency_graph = None

        def diagnostics(self):
            return {}

    monkeypatch.setattr(
        graph_command.scripts, 'load_injector', lambda _factory=None: DummyInjector()
    )

    def _record_print(message):
        calls.append(message)

    monkeypatch.setattr(graph_command.formatters, 'format_diagnostics', lambda _diag: 'DIAG')
    monkeypatch.setattr(graph_command, 'rich_print', _record_print)

    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--edges-summary'])
    assert result.exit_code == 0
    assert calls[0] == 'DIAG'
    assert 'Edge Summary' in calls[1]
    assert 'Strong' in calls[1]
    assert '0' in calls[1]


def test_init_completions_success(tmp_path, monkeypatch):
    class FakeResult:
        def __init__(self, returncode):
            self.returncode = returncode

    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)
    monkeypatch.setattr(
        'di_effect_cli.doctor.commands.init_command.subprocess.run',
        lambda *_args, **_kwargs: FakeResult(0),
    )
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['init', '--completions', '--completions-output', str(tmp_path / 'out')],
    )
    assert result.exit_code == 0
    assert 'Completions written to' in _plain(result.output)

"""Tests for scripts.run.run_openspec_container_mcp_smoke."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.run import run_openspec_container_mcp_smoke as module

# ============================================================================
# Helpers
# ============================================================================


class _Result:
    def __init__(self, returncode: int = 0, stdout: str = '', stderr: str = '') -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


# ============================================================================
# Tests
# ============================================================================


def test_run_applies_cli_options_before_writing_report(tmp_path: Path, monkeypatch) -> None:
    lines = []
    calls = {}

    def fake_apply_cli_options(
        ctx,
        args,
        *,
        config_path,
        config_section,
        log_json,
        script_path,
    ) -> None:
        calls['ctx'] = ctx
        calls['config_path'] = config_path
        calls['config_section'] = config_section
        calls['log_json'] = log_json
        calls['script_path'] = script_path
        args.report_json = 'var/artifacts/openspec/overridden.json'
        args.service = 'override-service'

    monkeypatch.setattr(module, 'apply_cli_options', fake_apply_cli_options)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_run_container_smoke',
        lambda root, *, service: {'ok': True, 'repo_root': root.as_posix(), 'service': service},
    )
    monkeypatch.setattr(module, 'emit_line', lines.append)

    exit_code = module.run(
        ctx=None,
        report_json='var/artifacts/openspec/original.json',
        service='openspec',
        config_path='tooling.toml',
        config_section='scripts.run.run_openspec_container_mcp_smoke',
        log_json=False,
    )

    payload = json.loads(
        (tmp_path / 'var/artifacts/openspec/overridden.json').read_text(encoding='utf-8')
    )

    assert exit_code == 0
    assert payload['service'] == 'override-service'
    assert calls == {
        'ctx': None,
        'config_path': 'tooling.toml',
        'config_section': 'scripts.run.run_openspec_container_mcp_smoke',
        'log_json': False,
        'script_path': Path(module.__file__),
    }
    assert lines == [
        'OpenSpec container MCP smoke: status=pass json={0}'.format(
            tmp_path / 'var/artifacts/openspec/overridden.json'
        )
    ]


def test_run_container_smoke_includes_env_file_in_compose_args(
    tmp_path: Path,
    monkeypatch,
) -> None:
    env_file = tmp_path / '.env.tools'
    compose_file = tmp_path / 'compose.yaml'
    env_file.write_text('X=1\n', encoding='utf-8')
    compose_file.write_text('services: {}\n', encoding='utf-8')

    commands = []

    def fake_run_command(command, cwd, capture_output, check):
        commands.append((command, cwd, capture_output, check))
        return _Result(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'resolve_tools_env_file', lambda root: env_file)
    monkeypatch.setattr(module, 'AGENTIC_COMPOSE_REL_PATH', Path('compose.yaml'))
    monkeypatch.setattr(module.shutil, 'which', lambda name: 'docker' if name == 'docker' else None)
    monkeypatch.setattr(module, 'run_command', fake_run_command)

    report = module._run_container_smoke(tmp_path, service='openspec')  # noqa: SLF001

    expected_base = [
        'docker',
        'compose',
        '--env-file',
        str(env_file),
        '-f',
        str(compose_file),
    ]

    assert report['ok'] is True
    assert report['compose_file'] == 'compose.yaml'
    assert report['env_file'] == '.env.tools'
    assert commands == [
        ([*expected_base, 'up', '-d', '--build', 'openspec'], tmp_path, True, False),
        (
            [
                *expected_base,
                'exec',
                '-T',
                'openspec',
                'python',
                '-m',
                'di_effect_tooling.mcp',
                'smoke',
                '--servers',
                'openspec',
            ],
            tmp_path,
            True,
            False,
        ),
    ]

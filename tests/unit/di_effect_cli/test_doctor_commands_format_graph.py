"""Tests for doctor format and graph command flows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.commands.graph as graph_command
import di_effect_cli.doctor.extensions.scaffold as scaffold
import di_effect_cli.doctor.runtime.app as doctor_app
from tests._json import parse_json_mapping_text
from tests.unit.di_effect_cli._doctor import CommandResult
from tests.unit.di_effect_cli._doctor import plain_output
from tests.unit.di_effect_cli._doctor_commands import _GraphInjector
from tests.unit.di_effect_cli._doctor_commands import _GraphStub

# ============================================================================
# Tests
# ============================================================================


def test_format_command_allowlisted_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path
    target = root / 'resources' / 'locks' / 'format-compliance.lock.json'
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['path'] == 'resources/locks/format-compliance.lock.json'
    assert payload['recommended_format'] == 'json'
    assert payload['policy_status'] == 'ok'
    assert payload['allowlist']['json_allowed'] is True


def test_format_command_strict_json_violation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'toml'
    assert 'JSON allowlist violation' in payload['violations'][0]


def test_format_command_yaml_violation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'yaml'
    assert any('only allowed under' in item for item in payload['violations'])
    assert payload['next_steps'][0].startswith('Move under a tool-bound prefix')


def test_format_command_disallowed_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'toml'
    assert payload['violations'] == ['Changed-test impact-map is retired; remove the file.']
    assert payload['next_steps'][0] == 'Remove the file; changed-test routing is structural now.'


def test_format_command_schema_json_allowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['policy_status'] == 'ok'
    assert payload['recommended_format'] == 'json'
    assert 'schema' in payload['rationale']


def test_format_command_lock_path_recommends_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'json'
    assert payload['next_steps'][0].startswith('Migrate to TOML or move under an allowlisted')


def test_format_command_test_path_recommends_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'json'


def test_format_command_no_repo_root_defaults(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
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
    payload = parse_json_mapping_text(plain_output(result.output))
    assert payload['extension'] == ''
    assert payload['policy_status'] == 'ok'
    assert payload['recommended_format'] == 'toml'


def test_graph_command_json_output(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    injector = _GraphInjector(
        diagnostics={'graph_edges': {'strong': 1, 'lazy': 2, 'total': 3}},
        dependency_graph=_GraphStub(
            json_payload=lambda include_lazy: {'lazy': include_lazy},
            mermaid_payload='mermaid',
        ),
    )

    monkeypatch.setattr(
        graph_command.command_support,
        'load_injector',
        lambda _factory=None: injector,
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


def test_graph_command_edges_summary_and_exports(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {'print': [], 'output': []}
    injector = _GraphInjector(
        diagnostics={'graph_edges': {'strong': 2, 'lazy': 1, 'total': 3}},
        dependency_graph=_GraphStub(
            json_payload='json:{0}'.format,
            mermaid_payload='mermaid:{0}'.format,
        ),
    )

    monkeypatch.setattr(
        graph_command.command_support,
        'load_injector',
        lambda _factory=None: injector,
    )

    def _record_print(message: object) -> None:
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


def test_graph_command_edges_summary_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    injector = _GraphInjector(diagnostics={}, dependency_graph=None)

    monkeypatch.setattr(
        graph_command.command_support,
        'load_injector',
        lambda _factory=None: injector,
    )

    def _record_print(message: object) -> None:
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


def test_init_completions_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)
    monkeypatch.setattr(
        'di_effect_cli.doctor.commands.init_command.subprocess.run',
        lambda *_args, **_kwargs: CommandResult(0),
    )
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['init', '--completions', '--completions-output', str(tmp_path / 'out')],
    )
    assert result.exit_code == 0
    assert 'Completions written to' in plain_output(result.output)

"""Tests for the doctor format command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.commands.format as format_command
import di_effect_cli.doctor.extensions.scaffold as scaffold
import di_effect_cli.doctor.runtime.app as doctor_app

# ============================================================================
# Tests
# ============================================================================


def test_format_command_json_strict_violation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'notes.json'
    target.write_text('{"ok": true}\n', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)

    captured = {}

    def _emit(payload: object) -> None:
        captured['payload'] = payload

    monkeypatch.setattr(format_command, 'emit_json', _emit)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--json', '--strict'],
    )

    assert result.exit_code == 1
    payload = captured['payload']
    assert payload['policy_status'] == 'violation'
    assert payload['recommended_format'] == 'toml'
    assert payload['allowlist']['json_allowed'] is False


def test_format_command_text_ok(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = tmp_path / 'resources' / 'schema' / 'sample.schema.json'
    target.parent.mkdir(parents=True)
    target.write_text('{"ok": true}\n', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)

    lines = []

    def _record(message: object) -> None:
        lines.append(message)

    monkeypatch.setattr(format_command, 'rich_print', _record)

    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'format', '--path', str(target)])

    assert result.exit_code == 0
    assert any('Format Guidance' in line for line in lines)
    assert any('Policy status' in line and 'ok' in line for line in lines)
    assert any('Recommendation' in line for line in lines)
    assert any('Next Steps' in line for line in lines)


def test_format_command_text_strict_disallowed_json(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / '.config' / 'ci' / 'test-impact-map.json'
    target.parent.mkdir(parents=True)
    target.write_text('{"ok": true}\n', encoding='utf-8')
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)

    lines = []

    def _record(message: object) -> None:
        lines.append(message)

    monkeypatch.setattr(format_command, 'rich_print', _record)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'format', '--path', str(target), '--strict'],
    )

    assert result.exit_code == 1
    assert any('Violations' in line for line in lines)
    assert any('Changed-test impact-map is retired; remove the file.' in line for line in lines)
    assert any('Remove the file; changed-test routing is structural now.' in line for line in lines)


def test_policy_violations_extension_allowlist() -> None:
    violations = format_command._policy_violations('config/app.yaml', '.yaml')
    assert violations
    assert 'only allowed under' in violations[0]


def test_next_steps_for_json_violation() -> None:
    steps = format_command._next_steps('config/app.json', '.json', ['violation'])
    assert steps[0].startswith('Migrate to TOML')
    assert 'Reference:' in steps[-1]


def test_policy_violations_txt_is_restricted() -> None:
    violations = format_command._policy_violations('docs/notes/todo.txt', '.txt')
    assert violations
    assert '.txt only allowed' in violations[0]


def test_next_steps_for_txt_violation() -> None:
    steps = format_command._next_steps('docs/notes/todo.txt', '.txt', ['violation'])
    assert steps[0].startswith('Use Markdown')
    assert 'Reference:' in steps[-1]

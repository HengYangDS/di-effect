"""Tests for doctor plan command error handling."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.commands.plan as plan_command
import di_effect_cli.doctor.runtime.app as doctor_app
from tests._json import write_json_document_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_cli._doctor import plain_output

# ============================================================================
# Tests
# ============================================================================


def test_plan_command_import_with_factory_rejected() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', '-', '--factory', 'demo:build'],
    )
    assert result.exit_code != 0
    assert '--import cannot be combined with --factory' in plain_output(result.output)


def test_plan_command_import_with_prune_rejected(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': []}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--prune'],
    )
    assert result.exit_code != 0
    assert '--import cannot be combined with --factory' in plain_output(result.output)


def test_plan_command_import_with_prune_strict_rejected(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': []}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--prune-strict'],
    )
    assert result.exit_code != 0
    assert '--import cannot be combined with --factory' in plain_output(result.output)


def test_plan_command_invalid_filter(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': []}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--filter', 'bad'],
    )
    assert result.exit_code != 0
    assert 'Invalid plan filter' in plain_output(result.output)


def test_plan_command_import_invalid_json(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text('{', encoding='utf-8')
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot)],
    )
    assert result.exit_code != 0
    assert 'Invalid JSON in plan snapshot' in plain_output(result.output)


def test_plan_command_negative_limit(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': []}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--limit', '-1'],
    )
    assert result.exit_code != 0
    assert '--limit must be non-negative' in plain_output(result.output)


def test_plan_command_limit_slices_output(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(
        snapshot,
        {'plans': [{'plan_id': 'p1', 'computation': 'c1'}]},
        indent=None,
    )
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--limit', '0'],
    )
    assert result.exit_code == 0
    assert 'No cached plans.' in plain_output(result.output)


def test_plan_command_strict_non_json(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': [{'compatible': False}]}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--check'],
    )
    assert result.exit_code == 1
    output = plain_output(result.output)
    assert 'Plan Cache Check Failed' in output
    assert 'Incompatible plans' in output


def test_plan_command_export_stdout(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': []}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--export', '-', '--json'],
    )
    assert result.exit_code == 0
    assert '"plans"' in plain_output(result.output)


def test_plan_command_export_stdout_no_json(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': []}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--export', '-'],
    )
    assert result.exit_code == 0
    assert '"plans"' in plain_output(result.output)


def test_plan_command_prune_strict_json(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _plan_cache_prune(strict: object = False) -> int:
        captured['prune_strict'] = strict
        return 2

    injector = TestNamespace(
        plan_cache_prune=_plan_cache_prune,
        plan_cache_snapshot=lambda: {'plans': [{'plan_id': 'p1', 'compatible': True}]},
    )

    monkeypatch.setattr(
        plan_command.command_support,
        'load_injector',
        lambda _factory=None: injector,
    )
    monkeypatch.setattr(plan_command.plans, 'filter_plans', lambda plans, _filter: plans)
    monkeypatch.setattr(
        plan_command, 'emit_json', lambda payload: captured.setdefault('payload', payload)
    )

    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plan', '--prune-strict', '--json'])
    assert result.exit_code == 0
    assert captured['prune_strict'] is True
    assert captured['payload']['pruned'] == 2


def test_plan_command_strict_json_exit(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    write_json_document_file(snapshot, {'plans': [{'compatible': False}]}, indent=None)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--json', '--check'],
    )
    assert result.exit_code == 1
    assert '"plans"' in plain_output(result.output)

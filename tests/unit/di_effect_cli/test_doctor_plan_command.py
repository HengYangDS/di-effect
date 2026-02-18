"""Tests for doctor plan command error handling."""

# ============================================================================
# Imports
# ============================================================================

import json

from typer.testing import CliRunner

from di_effect_cli.doctor import app as doctor_app

# ============================================================================
# Tests
# ============================================================================


def test_plan_command_import_with_factory_rejected():
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', '-', '--factory', 'demo:build'],
    )
    assert result.exit_code != 0
    assert '--import cannot be combined with --factory' in result.output


def test_plan_command_invalid_filter(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text(json.dumps({'plans': []}), encoding='utf-8')
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--filter', 'bad'],
    )
    assert result.exit_code != 0
    assert 'Invalid plan filter' in result.output


def test_plan_command_import_invalid_json(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text('{', encoding='utf-8')
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot)],
    )
    assert result.exit_code != 0
    assert 'Invalid JSON in plan snapshot' in result.output


def test_plan_command_negative_limit(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text(json.dumps({'plans': []}), encoding='utf-8')
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--limit', '-1'],
    )
    assert result.exit_code != 0
    assert '--limit must be non-negative' in result.output


def test_plan_command_limit_slices_output(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text(
        json.dumps({'plans': [{'plan_id': 'p1', 'computation': 'c1'}]}),
        encoding='utf-8',
    )
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--limit', '0'],
    )
    assert result.exit_code == 0
    assert 'No cached plans.' in result.output


def test_plan_command_strict_non_json(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text(json.dumps({'plans': [{'compatible': False}]}), encoding='utf-8')
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--check'],
    )
    assert result.exit_code == 1
    assert 'Plan cache check failed.' in result.output


def test_plan_command_export_stdout(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text(json.dumps({'plans': []}), encoding='utf-8')
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--export', '-', '--json'],
    )
    assert result.exit_code == 0
    assert '"plans"' in result.output


def test_plan_command_export_stdout_no_json(tmp_path):
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text(json.dumps({'plans': []}), encoding='utf-8')
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(snapshot), '--export', '-'],
    )
    assert result.exit_code == 0
    assert '"plans"' in result.output

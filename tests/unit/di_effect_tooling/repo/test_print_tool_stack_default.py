"""Tests for di_effect_tooling.repo.tool_stack.print_default."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from typer.testing import CliRunner

import di_effect_tooling.repo.tool_stack.print_default as module
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import DATAHUB_COMPOSE_REL
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import capture_structured_reports

# ============================================================================
# Test Data
# ============================================================================

RUNNER = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_main_prints_supported_tool_stack_default(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_emit_lines(monkeypatch, module)

    code = module.main(['autonomy.compose_rel'])

    assert code == 0
    assert emitted == [AUTONOMY_COMPOSE_REL]


def test_main_prints_datahub_tool_stack_default(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_emit_lines(monkeypatch, module)

    code = module.main(['datahub.compose_rel'])

    assert code == 0
    assert emitted == [DATAHUB_COMPOSE_REL]


def test_main_prints_autonomy_gate_image(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'autonomy_gate_image', lambda: 'di-effect-autonomy-gate:test')

    code = module.main(['autonomy.gate_image'])

    assert code == 0
    assert emitted == ['di-effect-autonomy-gate:test']


def test_main_rejects_unknown_tool_stack_default_key(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_structured_reports(monkeypatch, module)

    code = module.main(['unknown.key'])

    assert code == 2
    report = emitted[-1]
    assert report.startswith('Tool Stack Default Key Error\n')
    assert 'Unsupported tool-stack default key.' in report
    assert 'unknown.key' in report
    assert 'Supported Keys' in report


def test_main_rejects_missing_tool_stack_default_key(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_structured_reports(monkeypatch, module)

    code = module.main([])

    assert code == 2
    report = emitted[-1]
    assert report.startswith('Tool Stack Default Usage Error\n')
    assert 'Expected exactly one tool-stack default key.' in report
    assert 'Supported Keys' in report


def test_cli_help_reports_supported_key_argument() -> None:
    result = invoke_with_stable_terminal(RUNNER, module.app, ['--help'])

    assert result.exit_code == 0
    output = unwrapped_plain_output(result.output)
    assert 'Print one canonical tool-stack default value.' in output
    assert 'KEY' in output
    assert 'Supported tool-stack default key.' in output

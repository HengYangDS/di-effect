"""Tests for ``di_effect_cli.output``."""

# ============================================================================
# Imports
# ============================================================================

import io
import json

import pytest

import di_effect_cli.output as output
from di_effect_cli.report import section_payload

# ============================================================================
# Tests
# ============================================================================


def test_configure_logging_sets_and_clears_the_json_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(output.LOG_JSON_ENV, raising=False)
    assert output.is_log_json() is False

    output.configure_logging(log_json=True)
    assert output.is_log_json() is True

    output.configure_logging(log_json=False)
    assert output.is_log_json() is False


def test_is_log_json_treats_an_unreadable_flag_as_text_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(output.LOG_JSON_ENV, "not-a-boolean")

    assert output.is_log_json() is False


def test_emit_line_writes_the_message_unchanged_in_text_mode(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(output.LOG_JSON_ENV, raising=False)

    output.emit_line("{braces} stay", ignored="field")

    assert capsys.readouterr().out == "{braces} stay\n"


def test_emit_report_keeps_structured_sections_in_json_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(output.LOG_JSON_ENV, "1")
    stream = io.StringIO()
    sections = [section_payload("Summary", rows=[("Input", "alpha")])]

    output.emit_report("Resolved Resource", sections, report_type="resolved", stream=stream)

    record = json.loads(stream.getvalue())
    assert record["level"] == "info"
    assert record["message"] == "Resolved Resource\n=================\n\nSummary\n  Input : alpha"
    assert record["report_type"] == "resolved"
    assert record["report_title"] == "Resolved Resource"
    assert record["report_sections"] == sections

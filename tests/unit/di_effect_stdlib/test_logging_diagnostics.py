"""Tests for structured diagnostics on standard error."""

# ============================================================================
# Imports
# ============================================================================

import io
import logging

import pytest

import di_effect_stdlib.logging.diagnostics as diagnostics
from tests._json import parse_json_mapping_text

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _reset_diagnostics(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    logger = logging.getLogger(diagnostics._LOGGER_NAME)
    logger.handlers.clear()
    logger.setLevel(logging.NOTSET)


class _Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


# ============================================================================
# Tests
# ============================================================================


def test_non_terminal_stderr_writes_one_json_line(capsys: pytest.CaptureFixture[str]) -> None:
    diagnostics.configure_diagnostics()
    logger = diagnostics.diagnostic_logger("tests.task")

    logger.error("task failed", extra={"fields": {"task": "extract"}})

    lines = capsys.readouterr().err.splitlines()
    assert len(lines) == 1
    payload = parse_json_mapping_text(lines[0])
    assert payload["level"] == "error"
    assert payload["message"] == "task failed"
    assert payload["task"] == "extract"


def test_terminal_stderr_writes_a_human_record(monkeypatch: pytest.MonkeyPatch) -> None:
    terminal = _Terminal()
    monkeypatch.setattr(diagnostics.sys, "stderr", terminal)
    diagnostics.configure_diagnostics()
    logger = diagnostics.diagnostic_logger("tests.task")

    logger.warning("slow task", extra={"fields": {"seconds": 2}})

    assert terminal.getvalue() == "warn: slow task seconds=2\n"


def test_log_format_overrides_the_stream_choice(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    terminal = _Terminal()
    monkeypatch.setattr(diagnostics.sys, "stderr", terminal)
    monkeypatch.setenv("LOG_FORMAT", "json")
    diagnostics.configure_diagnostics()
    diagnostics.diagnostic_logger("tests.task").info("json on a terminal")
    assert parse_json_mapping_text(terminal.getvalue().strip())["message"] == "json on a terminal"

    fake = io.StringIO()
    monkeypatch.setattr(diagnostics.sys, "stderr", fake)
    monkeypatch.setenv("LOG_FORMAT", "human")
    diagnostics.diagnostic_logger("tests.task").info("human off a terminal")
    assert fake.getvalue() == "info: human off a terminal\n"
    assert capsys.readouterr().err == ""


def test_debug_is_enabled_by_the_caller(monkeypatch: pytest.MonkeyPatch) -> None:
    stream = io.StringIO()
    monkeypatch.setattr(diagnostics.sys, "stderr", stream)
    logger = diagnostics.diagnostic_logger("tests.level")
    diagnostics.configure_diagnostics()
    logger.debug("hidden")
    logger.info("shown")
    diagnostics.configure_diagnostics("debug")
    logger.debug("visible")

    lines = stream.getvalue().splitlines()
    assert [parse_json_mapping_text(line)["message"] for line in lines] == ["shown", "visible"]
    assert [parse_json_mapping_text(line)["level"] for line in lines] == ["info", "debug"]


def test_repeated_configuration_keeps_one_handler(capsys: pytest.CaptureFixture[str]) -> None:
    diagnostics.configure_diagnostics()
    diagnostics.configure_diagnostics()
    diagnostics.configure_diagnostics("warn")

    logger = logging.getLogger(diagnostics._LOGGER_NAME)
    assert sum(isinstance(handler, diagnostics._StderrHandler) for handler in logger.handlers) == 1
    diagnostics.diagnostic_logger("tests.task").warning("once")
    lines = capsys.readouterr().err.splitlines()
    assert len(lines) == 1
    assert parse_json_mapping_text(lines[0])["message"] == "once"


def test_records_follow_the_current_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    diagnostics.configure_diagnostics()
    first = io.StringIO()
    second = io.StringIO()
    monkeypatch.setattr(diagnostics.sys, "stderr", first)
    diagnostics.diagnostic_logger("tests.task").error("before")
    monkeypatch.setattr(diagnostics.sys, "stderr", second)
    diagnostics.diagnostic_logger("tests.task").error("after")

    assert parse_json_mapping_text(first.getvalue().strip())["message"] == "before"
    assert parse_json_mapping_text(second.getvalue().strip())["message"] == "after"


def test_exception_record_carries_the_failure_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    diagnostics.configure_diagnostics()
    logger = diagnostics.diagnostic_logger("tests.task")
    try:
        raise RuntimeError("missing sdk")
    except RuntimeError:
        logger.exception("task failed", extra={"fields": {"task": "extract"}})

    payload = parse_json_mapping_text(capsys.readouterr().err.strip())
    assert payload["level"] == "error"
    assert payload["message"] == "task failed: missing sdk"
    assert payload["task"] == "extract"

"""Tests for ``di_effect_cli.errors``."""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import NoReturn

import pytest
from cyclopts import App

import di_effect_cli.errors as errors
from di_effect_cli.output import LOG_JSON_ENV
from tests._cli_app import invoke

# ============================================================================
# Private Helpers
# ============================================================================


def _app(outcome: object) -> App:
    """Build an app whose ``run`` command returns the outcome, or raises it when it is an error."""
    app = App(name="demo")

    @app.command(name="run")
    def run(*, count: int = 0) -> object:
        """Return or raise the configured outcome."""
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    return app


@pytest.fixture(autouse=True)
def _text_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start every test in text mode with no evidence pointer and no debug flag."""
    for name in (LOG_JSON_ENV, errors.DEBUG_ENV, errors.EVIDENCE_LOG_ENV, errors.EVIDENCE_DIR_ENV):
        monkeypatch.delenv(name, raising=False)


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [(None, 0), (0, 0), (3, 3), (True, 0), (False, 1), ("text", 0)],
)
def test_run_app_maps_the_command_result_to_an_exit_code(outcome: object, expected: int) -> None:
    result = invoke(_app(outcome), ["run"])

    assert result.exit_code == expected
    assert result.output == ""


@pytest.mark.parametrize(
    "args", [["run", "--count", "x"], ["run", "--unknown"], ["missing"], ["run", "extra"]]
)
def test_run_app_maps_arguments_cyclopts_cannot_parse_to_the_usage_code(args: list[str]) -> None:
    result = invoke(_app(None), args)

    assert result.exit_code == errors.USAGE_EXIT_CODE == 2
    assert result.stdout == ""
    assert "Error" in result.stderr


def test_run_app_reports_a_usage_error_raised_by_a_command() -> None:
    result = invoke(_app(errors.UsageError("--a and --b are mutually exclusive.")), ["run"])

    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr == (
        "Error\n"
        "=====\n"
        "\n"
        "Summary\n"
        "  Message   : --a and --b are mutually exclusive.\n"
        "  Exit code : 2\n"
    )


def test_run_app_reports_a_cli_error_with_hint_and_evidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(errors.EVIDENCE_DIR_ENV, "var/evidence")

    result = invoke(_app(errors.CliError("failed", hint="try again")), ["run"])

    assert result.exit_code == 1
    assert result.stderr == (
        "Error\n"
        "=====\n"
        "\n"
        "Summary\n"
        "  Message : failed\n"
        "\n"
        "Hint\n"
        "  - try again\n"
        "\n"
        "Evidence\n"
        "  - var/evidence\n"
    )


def test_run_app_reports_errors_as_json_records_in_json_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(LOG_JSON_ENV, "1")

    result = invoke(_app(errors.CliError("failed", exit_code=4)), ["run"])

    record = json.loads(result.stderr)
    assert result.exit_code == 4
    assert record["level"] == "error"
    assert record["message"] == "failed"
    assert record["exit_code"] == 4
    assert record["hint"] is None
    assert record["evidence"] is None


def test_run_app_reports_runtime_failures_and_reraises_them_in_debug_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = invoke(_app(ValueError("boom")), ["run"])

    assert result.exit_code == 1
    assert "Message : boom" in result.stderr

    monkeypatch.setenv(errors.DEBUG_ENV, "1")
    with pytest.raises(ValueError, match="boom"):
        invoke(_app(ValueError("boom")), ["run"])


def test_run_app_lets_unexpected_exception_types_propagate() -> None:
    with pytest.raises(ZeroDivisionError):
        invoke(_app(ZeroDivisionError()), ["run"])


@pytest.mark.parametrize(
    ("code", "expected", "reported"),
    [(None, 0, ""), (7, 7, ""), ("  ", 1, ""), ("stopped", 1, "Message : stopped")],
)
def test_run_app_maps_system_exit(code: object, expected: int, reported: str) -> None:
    result = invoke(_app(SystemExit(code)), ["run"])

    assert result.exit_code == expected
    assert reported in result.stderr
    assert bool(result.stderr) is bool(reported)


def test_run_app_reports_an_interrupt_outside_a_command(monkeypatch: pytest.MonkeyPatch) -> None:
    def _interrupt(*_args: object, **_kwargs: object) -> NoReturn:
        raise KeyboardInterrupt

    app = _app(None)
    monkeypatch.setattr(App, "__call__", _interrupt)

    result = invoke(app, ["run"])

    assert result.exit_code == 130
    assert "Message   : Interrupted." in result.stderr

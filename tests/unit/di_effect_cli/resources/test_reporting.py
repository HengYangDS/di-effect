"""Tests for resource check reporting."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

import di_effect_cli.resources.reporting as reporting

# ============================================================================
# Tests
# ============================================================================


def test_issue_outcome_reports_summary_issues_and_hint(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = reporting.emit_issue_check_outcome(
        "Resource Schema",
        rows=[("Packs root", "/x/packs")],
        issues=["a: first", "b: second\ncontinued"],
        hint="Keep aligned.",
        success_title="Resource schema",
    )

    captured = capsys.readouterr()
    assert code == 1
    assert captured.err == ""
    assert captured.out == (
        "Resource Schema\n"
        "===============\n"
        "\n"
        "Summary\n"
        "  Status     : failed\n"
        "  Packs root : /x/packs\n"
        "  Issues     : 2\n"
        "\n"
        "Issues\n"
        "  - a: first\n"
        "  - b: second\n"
        "    continued\n"
        "\n"
        "Hint\n"
        "  - Keep aligned.\n"
    )


def test_issue_outcome_names_the_issue_section(capsys: pytest.CaptureFixture[str]) -> None:
    code = reporting.emit_issue_check_outcome(
        "Resource URI", issues=["x"], hint="h", issue_title="Validation issues"
    )

    assert code == 1
    assert capsys.readouterr().out == (
        "Resource URI\n"
        "============\n"
        "\n"
        "Summary\n"
        "  Status : failed\n"
        "  Issues : 1\n"
        "\n"
        "Validation issues\n"
        "  - x\n"
        "\n"
        "Hint\n"
        "  - h\n"
    )


@pytest.mark.parametrize(
    ("success_title", "line"),
    [(None, "Resource Schema passed."), ("Resource schema", "Resource schema passed.")],
)
def test_issue_outcome_reports_success_in_one_console_line(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    success_title: str | None,
    line: str,
) -> None:
    lines: list[object] = []
    monkeypatch.setattr(reporting, "emit_line", lines.append)

    code = reporting.emit_issue_check_outcome(
        "Resource Schema", issues=[], hint="unused", success_title=success_title
    )

    assert code == 0
    assert lines == [line]
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    ("reason", "line"),
    [
        (
            "resource registry not found: a/b.json",
            "Resource URI error: resource registry not found: a/b.json.",
        ),
        ("trailing dot. ", "Resource URI error: trailing dot."),
        ("", "Resource URI error."),
    ],
)
def test_check_error_goes_to_standard_error(
    capsys: pytest.CaptureFixture[str], reason: str, line: str
) -> None:
    reporting.emit_check_error("Resource URI", reason=reason)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == line + "\n"


@pytest.mark.parametrize("log_json", [False, True])
def test_emit_line_logs_single_lines_through_the_console_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], log_json: bool
) -> None:
    created: list[dict[str, object]] = []
    logged: list[tuple[str, str]] = []

    class Output:
        def __init__(self, **options: object) -> None:
            created.append(options)

        def log(self, level: str, message: str) -> None:
            logged.append((level, message))

    monkeypatch.setattr(reporting, "ConsoleOutput", Output)
    monkeypatch.setattr(reporting, "_OUTPUTS", {})
    if log_json:
        monkeypatch.setenv(reporting.LOG_JSON_ENV, "1")

    reporting.emit_line("Wrote resource: a.sql")
    reporting.emit_line(7)

    assert created == [{"name": "di-effect.cli", "json_output": log_json}]
    assert logged == [("info", "Wrote resource: a.sql"), ("info", "7")]
    assert capsys.readouterr().out == ""


def test_emit_line_writes_multiline_text_plainly(capsys: pytest.CaptureFixture[str]) -> None:
    reporting.emit_line("first\nsecond")

    captured = capsys.readouterr()
    assert captured.out == "first\nsecond\n"
    assert captured.err == ""


def test_json_log_mode_reports_one_payload_per_outcome(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(reporting.LOG_JSON_ENV, "1")

    code = reporting.emit_issue_check_outcome(
        "Resource Schema", rows=[("Packs root", "/x/packs")], issues=["a: first", "b"], hint="Keep."
    )
    reporting.emit_check_error("Resource URI", reason="resource registry not found: a/b.json")

    captured = capsys.readouterr()
    report = json.loads(captured.out)
    error = json.loads(captured.err)
    assert code == 1
    assert report.pop("ts")
    assert error.pop("ts")
    assert report == {
        "level": "error",
        "message": (
            "Resource Schema\n===============\n\nSummary\n  Status     : failed\n"
            "  Packs root : /x/packs\n  Issues     : 2\n\nIssues\n  - a: first\n  - b\n\n"
            "Hint\n  - Keep."
        ),
        "report_type": "check_failure",
        "report_title": "Resource Schema",
        "report_sections": [
            {
                "title": "Summary",
                "rows": [
                    {"label": "Status", "value": "failed"},
                    {"label": "Packs root", "value": "/x/packs"},
                    {"label": "Issues", "value": 2},
                ],
            },
            {"title": "Issues", "bullets": ["a: first", "b"]},
            {"title": "Hint", "bullets": ["Keep."]},
        ],
    }
    assert error == {
        "level": "info",
        "message": "Resource URI error: resource registry not found: a/b.json.",
    }

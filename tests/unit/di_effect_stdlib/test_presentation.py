"""Tests for command result rendering."""

# ============================================================================
# Imports
# ============================================================================

import os

import pytest

import di_effect_stdlib.presentation as presentation
from tests._json import parse_json_mapping_text

# ============================================================================
# Fixtures
# ============================================================================


def _no_terminal(*_args: object, **_kwargs: object) -> os.terminal_size:
    raise OSError("no terminal")


@pytest.fixture(autouse=True)
def _fixed_display(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(presentation.os, "get_terminal_size", _no_terminal)
    monkeypatch.delenv("COLUMNS", raising=False)


# ============================================================================
# Tests
# ============================================================================


def test_render_frame_puts_command_and_aligned_fields_first() -> None:
    text = presentation.render_frame(
        "quant_daily_register",
        "ok",
        [("process_name", "a_share_daily_e2e"), ("released", True)],
    )

    assert text == (
        "quant_daily_register: ok\n  process_name : a_share_daily_e2e\n  released     : yes\n"
    )


def test_render_frame_formats_empty_and_multiline_values() -> None:
    text = presentation.render_frame("cmd", "failed", [("reason", None), ("detail", "a\nb")])

    assert text == "cmd: failed\n  reason : -\n  detail : a\n           b\n"


def test_render_frame_renders_nested_values_as_compact_json() -> None:
    text = presentation.render_frame("cmd", "ok", [("start", {"code": 0, "msg": "success"})])

    assert text == 'cmd: ok\n  start : {"code":0,"msg":"success"}\n'


def test_render_frame_wraps_to_columns_with_hanging_indent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("COLUMNS", "24")

    text = presentation.render_frame("cmd", "ok", [("detail", "alpha beta gamma delta")])

    assert text == "cmd: ok\n  detail : alpha beta\n           gamma delta\n"


def test_render_frame_uses_the_terminal_width_before_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        presentation.os, "get_terminal_size", lambda _fd: os.terminal_size((30, 10))
    )
    monkeypatch.setenv("COLUMNS", "10")

    text = presentation.render_frame("cmd", "ok", [("detail", "alpha beta gamma delta")])

    assert text == "cmd: ok\n  detail : alpha beta gamma\n           delta\n"


def test_render_frame_counts_wide_characters_as_two_cells(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("COLUMNS", "16")

    text = presentation.render_frame("cmd", "ok", [("名称", "值"), ("id", "值值值值值值")])

    assert text == "cmd: ok\n  名称 : 值\n  id   : 值值值\n         值值值\n"


def test_render_document_indents_and_keeps_declared_key_order() -> None:
    text = presentation.render_document({"schema_version": 1, "ok": True, "result": "x"})

    assert text == '{\n  "schema_version": 1,\n  "ok": true,\n  "result": "x"\n}\n'
    assert list(parse_json_mapping_text(text)) == ["schema_version", "ok", "result"]


def test_emit_document_writes_to_standard_output(capsys: pytest.CaptureFixture[str]) -> None:
    presentation.emit_document({"schema_version": 1, "ok": True})

    assert parse_json_mapping_text(capsys.readouterr().out) == {"schema_version": 1, "ok": True}


def test_emit_frame_writes_to_standard_output(capsys: pytest.CaptureFixture[str]) -> None:
    presentation.emit_frame("quant_daily_export", "ok", [("output", "out.json")])

    assert capsys.readouterr().out == "quant_daily_export: ok\n  output : out.json\n"

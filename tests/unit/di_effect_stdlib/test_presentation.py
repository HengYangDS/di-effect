"""Tests for command result rendering."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.presentation as presentation
from tests._json import parse_json_mapping_text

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

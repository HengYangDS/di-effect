"""Tests for stdlib JSON document helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_stdlib.config.loaders.formats.json.parse as json_parse
from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_json_document_reads_list_payload() -> None:
    assert parse_json_document("[1, 2, 3]") == [1, 2, 3]


def test_parse_json_document_uses_the_standard_json_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def _loads(payload: object) -> object:
        calls.append(payload)
        return {"ok": True}

    monkeypatch.setattr(json_parse.json, "loads", _loads)

    assert json_parse.parse_json_document('{"ok": true}') == {"ok": True}
    assert calls == ['{"ok": true}']


def test_load_json_document_reads_mapping_payload(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"meta": {"version": 1}}', encoding="utf-8")

    assert load_json_document(path) == {"meta": {"version": 1}}


def test_load_json_document_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text("\ufeff[1, 2, 3]", encoding="utf-8")

    with pytest.raises(ValueError):
        load_json_document(path)


def test_load_json_document_raises_value_error_for_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    write_json_text_file(path, "{bad json")

    with pytest.raises(ValueError):
        load_json_document(path)


def test_load_json_document_raises_os_error_for_missing_path(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        load_json_document(tmp_path / "missing.json")


def test_write_json_document_supports_default_encoder(tmp_path: Path) -> None:
    path = tmp_path / "config.json"

    write_json_document(path, {"path": Path("demo.txt")}, default=str)

    assert path.read_text(encoding="utf-8") == '{\n  "path": "demo.txt"\n}\n'

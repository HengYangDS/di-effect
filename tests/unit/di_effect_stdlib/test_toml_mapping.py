"""Tests for stdlib TOML mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_stdlib.config.loaders.formats.toml as toml_module

# ============================================================================
# Tests
# ============================================================================


def test_load_toml_mapping_reads_top_level_table(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    toml_module.write_toml_mapping(path, {"meta": {"version": 1}})

    assert toml_module.load_toml_mapping(path) == {"meta": {"version": 1}}


def test_parse_toml_mapping_reads_top_level_table() -> None:
    assert toml_module.parse_toml_mapping("[meta]\nversion = 1\n") == {"meta": {"version": 1}}


def test_load_toml_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    toml_module.write_toml_text(path, "\ufeff[meta]\nversion = 1\n")

    with pytest.raises(ValueError):
        toml_module.load_toml_mapping(path)


def test_load_optional_toml_mapping_returns_empty_when_missing(tmp_path: Path) -> None:
    assert toml_module.load_optional_toml_mapping(tmp_path / "missing.toml") == {}


def test_load_optional_toml_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    toml_module.write_toml_text(path, "\ufeff[meta]\nversion = 1\n", encoding="utf-8")

    with pytest.raises(ValueError):
        toml_module.load_optional_toml_mapping(path)


def test_load_toml_mapping_supports_decode_error_strategy(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_bytes(b'[meta]\nlabel = "' + b"\xff" + b'"\n')

    result = toml_module.load_toml_mapping(path, errors="replace")

    assert result == {"meta": {"label": "\ufffd"}}


def test_load_toml_mapping_supports_text_resource_objects() -> None:
    class _Resource:
        @staticmethod
        def read_text(*, encoding: str) -> str:
            assert encoding == "utf-8"
            return "[meta]\nversion = 1\n"

    assert toml_module.load_toml_mapping(_Resource(), encoding="utf-8") == {"meta": {"version": 1}}


def test_parse_toml_mapping_supports_explicit_tomllib_override() -> None:
    class _CompatTomllib:
        @staticmethod
        def loads(content: str) -> object:
            assert content == "payload"
            return {"compat": True}

    assert toml_module.parse_toml_mapping("payload", tomllib_module=_CompatTomllib) == {
        "compat": True
    }


def test_dump_toml_mapping_supports_explicit_tomli_w_dependency() -> None:
    class _CompatTomliW:
        @staticmethod
        def dumps(payload: object) -> str:
            assert payload == {"meta": {"version": 1}}
            return "[meta]\nversion = 1\n"

    class _CompatDependency:
        available = True

        @staticmethod
        def require(_feature: str) -> object:
            return _CompatTomliW

    assert (
        toml_module.dump_toml_mapping(
            {"meta": {"version": 1}},
            tomli_w_dependency=_CompatDependency(),
        )
        == "[meta]\nversion = 1\n"
    )


def test_load_toml_mapping_supports_explicit_read_text_override() -> None:
    def _compat_read_text(_path: object, *, encoding: str, errors: object = None) -> str:  # noqa: ANN001
        assert encoding == "utf-8"
        assert errors is None
        return "[meta]\nversion = 1\n"

    assert toml_module.load_toml_mapping("ignored", read_text_fn=_compat_read_text) == {
        "meta": {"version": 1}
    }


def test_load_toml_mapping_rejects_non_mapping_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "config.toml"
    toml_module.write_toml_mapping(path, {"meta": {"version": 1}})

    with pytest.raises(TypeError, match="top-level table"):
        toml_module.load_toml_mapping(path, parse_toml_mapping_fn=lambda _content: ["bad"])


def test_dump_toml_mapping_serializes_array_of_tables() -> None:
    payload = {
        "metadata": {"version": 1},
        "collection": [
            {
                "id": "start",
                "label": "Start",
                "entries": ["docs/guide.md"],
            }
        ],
    }

    rendered = toml_module.dump_toml_mapping(payload)

    assert "[[collection]]" in rendered
    assert 'id = "start"' in rendered
    assert toml_module.parse_toml_mapping(rendered) == payload


def test_write_toml_mapping_creates_parents_and_uses_lf(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "config.toml"

    toml_module.write_toml_mapping(path, {"meta": {"version": 1}}, ensure_parent=True)

    assert path.read_bytes() == b"[meta]\nversion = 1\n"


def test_write_toml_text_preserves_curated_content(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    content = "# curated comment\n[meta]\nversion = 1\n"

    toml_module.write_toml_text(path, content)

    assert path.read_text(encoding="utf-8") == content

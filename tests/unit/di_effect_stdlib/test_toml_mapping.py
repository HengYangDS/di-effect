"""Tests for stdlib TOML mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from pathlib import Path

import di_effect_stdlib.config.loaders.formats.toml as toml_module

# ============================================================================
# Tests
# ============================================================================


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
    assert tomllib.loads(rendered) == payload


def test_write_toml_mapping_creates_parents_and_uses_lf(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "config.toml"

    toml_module.write_toml_mapping(path, {"meta": {"version": 1}}, ensure_parent=True)

    assert path.read_bytes() == b"[meta]\nversion = 1\n"


def test_write_toml_text_preserves_curated_content(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    content = "# curated comment\n[meta]\nversion = 1\n"

    toml_module.write_toml_text(path, content)

    assert path.read_text(encoding="utf-8") == content

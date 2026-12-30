"""Regression tests for the 2026-12-30 repository audit findings in di-effect-stdlib."""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
from pathlib import Path

import pytest

from di_effect_stdlib.casting import converters as converters_module
from di_effect_stdlib.casting.core import cast
from di_effect_stdlib.config.environ import get_env_raw
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from di_effect_stdlib.config.sources.layers.environment import EnvironmentSource
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.resources.resolver import parse_resource_uri

# ============================================================================
# Tests
# ============================================================================


def test_resource_uri_refuses_a_parent_pack() -> None:
    with pytest.raises(ValueError, match="path names"):
        parse_resource_uri("res://org/../sql/common/scope/x@v1")


def test_empty_environ_mapping_reads_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ZZ_AUDIT_KEY", "hostvalue")
    assert get_env_raw("ZZ_AUDIT_KEY", environ={}) is None


def test_empty_environment_variable_keeps_the_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ZZ_AUDIT_EMPTY", "")
    assert EnvironmentSource().get("ZZ_AUDIT_EMPTY", object, {}) is None


def test_dotenv_bare_key_is_skipped(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text("NAME\nOTHER=1\n", encoding="utf-8")
    assert load_env_file(str(path)) == {"OTHER": "1"}


def test_write_text_failure_keeps_previous_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "data.txt"
    target.write_text("old", encoding="utf-8")

    def fail_replace(_self: Path, _target: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="disk full"):
        write_text(target, "new")
    assert target.read_text(encoding="utf-8") == "old"
    assert [item.name for item in tmp_path.iterdir()] == ["data.txt"]


def test_date_only_casts_to_midnight_from_the_stdlib_parser(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        converters_module, "_get_isoparse", lambda: converters_module._stdlib_isoparse
    )
    assert cast("2024-01-02", dt.datetime) == dt.datetime(2024, 1, 2)

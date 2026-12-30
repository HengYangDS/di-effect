"""Regression tests for the 2026-12-30 repository audit findings in di-effect-cli."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from cyclopts import App

import di_effect_cli.doctor.extensions.inspection as plugins
import di_effect_cli.doctor.runtime.app as doctor_app
from di_effect_cli.doctor.output import writers as output_writers
from di_effect_cli.resources.packs.mutation import PackInitRequest
from di_effect_cli.resources.packs.mutation import run_resource_init_pack
from tests._cli_app import invoke
from tests._doctor_plugin_doubles import DummyEntryPoint
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_init_pack_refuses_a_type_outside_the_pack(tmp_path: Path) -> None:
    request = PackInitRequest(
        name="p",
        org="di-effect",
        version="1.0.0",
        description="New resource pack.",
        types=["../../evil_dir"],
        owners=[],
        tags=[],
        registry="resources/registry/resources.json",
        packs_root="packs",
        with_metadata=False,
        overwrite=False,
    )
    assert run_resource_init_pack(tmp_path, request) == 1
    assert not (tmp_path / "evil_dir").exists()


def test_doctor_dash_output_is_raw(capsys: pytest.CaptureFixture[str]) -> None:
    payload = '{"tag":"[bold]red[/bold]","long":"' + "x" * 200 + '"}'
    output_writers.write_output("-", payload)
    out = capsys.readouterr().out
    assert payload in out


def test_plugins_json_strict_cache_hit_prints_json(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    entries = [DummyEntryPoint("alpha", App())]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    monkeypatch.setenv("DI_EFFECT_CLI_PLUGINS_CACHE", "1")
    monkeypatch.setenv("DI_EFFECT_CLI_PLUGINS_CACHE_PATH", str(tmp_path / "cache.json"))
    app = doctor_app.build_app()
    first = invoke(app, ["doctor", "plugins", "--strict", "--json"])
    assert first.exit_code == 0
    parse_json_mapping_text(first.output)
    second = invoke(app, ["doctor", "plugins", "--strict", "--json"])
    assert second.exit_code == 0
    payload = parse_json_mapping_text(second.output)
    assert "plugins" in payload

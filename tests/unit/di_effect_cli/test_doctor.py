"""Tests for doctor diagnostics helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest
from cyclopts import App

import di_effect_cli.doctor.extensions.inspection as plugins
import di_effect_cli.doctor.output.formatters as formatters
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.app as doctor_app
import di_effect_cli.doctor.runtime.injectors as injectors
from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from tests._cli_app import invoke
from tests._doctor_plugin_doubles import DummyDistribution
from tests._doctor_plugin_doubles import DummyEntryPoint
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    pass


class Baz:
    pass


def _build_injector() -> Injector:
    """Build injector."""
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    injector.register(Bar, Bar, scope=Scope.SINGLETON)
    injector.register(Baz, Baz, scope=Scope.SINGLETON)
    injector.add_dependency(Bar, Foo)
    injector.add_dependency(Bar, Baz, lazy=True)
    return injector


def _build_injector_with_plan() -> Injector:
    """Build injector with plan."""
    injector = Injector(config=DIConfig(auto_compile=True, compile_threshold=1))
    injector.register(Foo, Foo, scope=Scope.SINGLETON)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)
    return injector


def testformat_diagnostics_snapshot(snapshot: object) -> None:
    injector = _build_injector()
    text = formatters.format_diagnostics(injector.diagnostics())
    snapshot(text + "\n", name="doctor_graph_summary", ext="txt")


def testwrite_output_creates_file(tmp_path: Path) -> None:
    path = tmp_path / "diag.txt"
    output_writers.write_output(str(path), "ok")
    assert path.read_text(encoding="utf-8") == "ok"


def testload_injector_from_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double("doctor_test_module")

    def build_injector() -> object:
        return Injector()

    module.build_injector = build_injector
    monkeypatch.setitem(sys.modules, "doctor_test_module", module)
    injector = injectors.load_injector("doctor_test_module:build_injector")
    assert isinstance(injector, Injector)


# ============================================================================
# Tests
# ============================================================================


@pytest.fixture(autouse=True)
def _run_in_tmp_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run each command in tmp_path: `doctor plugins` writes a snapshot under `./build/`."""
    monkeypatch.chdir(tmp_path)


def test_graph_mermaid_snapshot(snapshot: object) -> None:
    injector = _build_injector()
    snapshot(injector.dependency_graph.to_mermaid() + "\n", name="doctor_graph_mermaid", ext="txt")


def test_doctor_cli_json_output(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(injectors, "load_injector", lambda _factory: _build_injector())
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "graph", "--json"])
    assert result.exit_code == 0
    assert '"registry_version"' in result.output


def test_doctor_edges_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(injectors, "load_injector", lambda _factory: _build_injector())
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "graph", "--edges-summary"])
    assert result.exit_code == 0
    assert "Edge Summary" in result.output
    assert "Strong" in result.output
    assert "Lazy" in result.output


def test_doctor_plan_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(injectors, "load_injector", lambda _factory: _build_injector_with_plan())
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plan"])
    assert result.exit_code == 0
    assert "Plan Cache Snapshot" in result.output
    assert "Plan " in result.output


def test_doctor_plan_json(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(injectors, "load_injector", lambda _factory: _build_injector_with_plan())
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plan", "--json"])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload["schema_version"]
    assert payload["plan_cache"]["size"] == 1
    assert payload["plans"][0]["plan_id"]
    assert payload["plans"][0]["valid"] is True


def test_doctor_graph_json_filters_lazy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(injectors, "load_injector", lambda _factory: _build_injector())
    app = doctor_app.build_app()

    graph_path = tmp_path / "graph.json"
    result = invoke(app, ["doctor", "graph", "--graph-json", str(graph_path)])
    assert result.exit_code == 0
    data = load_json_mapping_file(graph_path)
    assert data["schema_version"] == "1.1"
    assert any(edge["lazy"] for edge in data["edges"])

    strong_path = tmp_path / "graph_strong.json"
    result = invoke(
        app,
        ["doctor", "graph", "--graph-json", str(strong_path), "--strong-only"],
    )
    assert result.exit_code == 0
    data = load_json_mapping_file(strong_path)
    assert all(not edge["lazy"] for edge in data["edges"])


def test_doctor_graph_mermaid_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(injectors, "load_injector", lambda _factory: _build_injector())
    app = doctor_app.build_app()
    mermaid_path = tmp_path / "graph.mmd"
    result = invoke(app, ["doctor", "graph", "--graph-mermaid", str(mermaid_path)])
    assert result.exit_code == 0
    assert mermaid_path.exists()


def test_doctor_plugins_json(monkeypatch: pytest.MonkeyPatch) -> None:
    def build_plugin() -> object:
        return App()

    entries = [
        DummyEntryPoint("alpha", App()),
        DummyEntryPoint("beta", build_plugin),
        DummyEntryPoint("doctor", App()),
        DummyEntryPoint("invalid", object()),
        DummyEntryPoint("broken", RuntimeError("boom")),
    ]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--json"])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    statuses = {item["name"]: item["status"] for item in payload["plugins"]}
    assert statuses["alpha"] == "loaded"
    assert statuses["beta"] == "loaded"
    assert statuses["doctor"] == "reserved"
    assert statuses["invalid"] == "invalid"
    assert statuses["broken"] == "error"


def test_doctor_plugins_verbose(monkeypatch: pytest.MonkeyPatch) -> None:
    entries = [
        DummyEntryPoint(
            "alpha",
            App(),
            value="alpha.cli:app",
            dist=DummyDistribution("alpha-dist", "1.2.3"),
        ),
    ]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--json", "--verbose"])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    plugin = payload["plugins"][0]
    assert plugin["entrypoint"] == "alpha.cli:app"
    assert plugin["distribution"] == "alpha-dist"
    assert plugin["version"] == "1.2.3"


def test_doctor_plugins_manifest(monkeypatch: pytest.MonkeyPatch) -> None:
    def app() -> App:
        return App()

    app.manifest = lambda: TestNamespace(
        name="demo",
        plugin_type="cli",
        capabilities=("doctor.plugins",),
        events=("di.*",),
        schema_version=1,
        version="0.1.0",
    )

    entries = [DummyEntryPoint("alpha", app)]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    cli = doctor_app.build_app()
    result = invoke(cli, ["doctor", "plugins", "--json", "--verbose"])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    manifest = payload["plugins"][0]["manifest"]
    assert manifest["name"] == "demo"
    assert manifest["version"] == "0.1.0"


def test_doctor_plugins_manifest_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    def app() -> App:
        return App()

    app.manifest = lambda: {"name": "", "plugin_type": "", "schema_version": "bad", "events": [""]}

    entries = [DummyEntryPoint("alpha", app)]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    cli = doctor_app.build_app()
    result = invoke(cli, ["doctor", "plugins", "--json", "--check"])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    plugin = payload["plugins"][0]
    assert plugin["status"] == "loaded"
    assert plugin["message"] == "manifest invalid"
    assert plugin["manifest_errors"]


def test_doctor_plan_check_and_prune(monkeypatch: pytest.MonkeyPatch) -> None:
    injector = _build_injector_with_plan()
    injector.register(Bar, Bar, scope=Scope.SINGLETON)

    monkeypatch.setattr(injectors, "load_injector", lambda _factory: injector)
    app = doctor_app.build_app()

    result = invoke(app, ["doctor", "plan", "--json", "--check"])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    assert payload["plans"][0]["compatible"] is False

    result = invoke(app, ["doctor", "plan", "--json", "--prune-strict"])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload["pruned"]["removed"] == 1


def test_doctor_plan_filter_and_import_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    injector = _build_injector_with_plan()
    injector.register(Bar, Bar, scope=Scope.SINGLETON)

    monkeypatch.setattr(injectors, "load_injector", lambda _factory: injector)
    app = doctor_app.build_app()

    export_path = tmp_path / "plan_snapshot.json"
    result = invoke(app, ["doctor", "plan", "--export", str(export_path), "--json"])
    assert result.exit_code == 0
    exported = load_json_mapping_file(export_path)
    assert exported["plans"]

    result = invoke(
        app,
        ["doctor", "plan", "--import", str(export_path), "--json", "--filter", "incompatible"],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload["plans"]


def test_doctor_plugins_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    entries = [
        DummyEntryPoint("ok", App()),
        DummyEntryPoint("bad", object()),
    ]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)
    monkeypatch.setenv("DI_EFFECT_EVIDENCE_DIR", str(tmp_path))
    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "plugins", "--check"])
    assert result.exit_code == 1
    snapshot = tmp_path / plugins.PLUGIN_SNAPSHOT_NAME
    assert snapshot.exists()

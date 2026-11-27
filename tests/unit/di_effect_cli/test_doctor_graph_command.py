"""Tests for doctor format and graph command flows."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_cli.doctor.commands.graph as graph_command
import di_effect_cli.doctor.runtime.app as doctor_app
from tests._cli_app import invoke
from tests._doctor_command_fixtures import _GraphInjector
from tests._doctor_command_fixtures import _GraphStub

# ============================================================================
# Tests
# ============================================================================


def test_graph_command_json_output(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    injector = _GraphInjector(
        diagnostics={"graph_edges": {"strong": 1, "lazy": 2, "total": 3}},
        dependency_graph=_GraphStub(
            json_payload=lambda include_lazy: {"lazy": include_lazy},
            mermaid_payload="mermaid",
        ),
    )

    monkeypatch.setattr(
        graph_command.injectors,
        "load_injector",
        lambda _factory=None: injector,
    )
    monkeypatch.setattr(
        graph_command, "emit_json", lambda payload: captured.setdefault("payload", payload)
    )
    monkeypatch.setattr(
        graph_command, "rich_print", lambda _message: captured.setdefault("printed", True)
    )

    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "graph", "--json"])
    assert result.exit_code == 0
    assert captured["payload"]["graph_edges"]["total"] == 3
    assert "printed" not in captured


def test_graph_command_edges_summary_and_exports(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"print": [], "output": []}
    injector = _GraphInjector(
        diagnostics={"graph_edges": {"strong": 2, "lazy": 1, "total": 3}},
        dependency_graph=_GraphStub(
            json_payload="json:{0}".format,
            mermaid_payload="mermaid:{0}".format,
        ),
    )

    monkeypatch.setattr(
        graph_command.injectors,
        "load_injector",
        lambda _factory=None: injector,
    )

    def _record_print(message: object) -> None:
        calls["print"].append(message)

    monkeypatch.setattr(graph_command.formatters, "format_diagnostics", lambda _diag: "DIAG")
    monkeypatch.setattr(graph_command, "rich_print", _record_print)
    monkeypatch.setattr(
        graph_command.output_writers,
        "write_output",
        lambda path, payload: calls["output"].append((path, payload)),
    )

    app = doctor_app.build_app()
    result = invoke(
        app,
        [
            "doctor",
            "graph",
            "--edges-summary",
            "--graph-json",
            "-",
            "--graph-mermaid",
            "-",
            "--strong-only",
        ],
    )
    assert result.exit_code == 0
    assert calls["print"][0] == "DIAG"
    assert "Edge Summary" in calls["print"][1]
    assert "Strong" in calls["print"][1]
    assert "2" in calls["print"][1]
    assert calls["output"] == [("-", "json:False"), ("-", "mermaid:False")]


def test_graph_command_edges_summary_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    injector = _GraphInjector(diagnostics={}, dependency_graph=None)

    monkeypatch.setattr(
        graph_command.injectors,
        "load_injector",
        lambda _factory=None: injector,
    )

    def _record_print(message: object) -> None:
        calls.append(message)

    monkeypatch.setattr(graph_command.formatters, "format_diagnostics", lambda _diag: "DIAG")
    monkeypatch.setattr(graph_command, "rich_print", _record_print)

    app = doctor_app.build_app()
    result = invoke(app, ["doctor", "graph", "--edges-summary"])
    assert result.exit_code == 0
    assert calls[0] == "DIAG"
    assert "Edge Summary" in calls[1]
    assert "Strong" in calls[1]
    assert "0" in calls[1]

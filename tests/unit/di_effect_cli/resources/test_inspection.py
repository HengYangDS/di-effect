"""Tests for resource inspection helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_cli.resources.catalog.generation.defaults as defaults
import di_effect_cli.resources.inspection as inspection_module
from di_effect_cli.resources.catalog.generation.control import RegistryRequest

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def health_calls(monkeypatch: pytest.MonkeyPatch) -> tuple[list[tuple[object, ...]], list[int]]:
    """Record the in-process health checks and return the exit codes they will hand back."""
    calls: list[tuple[object, ...]] = []
    codes = [0, 0, 0, 0]

    def record(label: str) -> object:
        def check(*args: object) -> int:
            calls.append((label, *args))
            return codes[len(calls) - 1]

        return check

    monkeypatch.setattr(inspection_module, "run_registry", record("registry"))
    monkeypatch.setattr(inspection_module, "run_resource_schema_check", record("schema"))
    monkeypatch.setattr(inspection_module, "run_resource_uri_check", record("uris"))
    monkeypatch.setattr(inspection_module, "run_resource_locations_check", record("locations"))
    return calls, codes


# ============================================================================
# Tests
# ============================================================================


def test_run_resource_health_checks_runs_all_commands_on_success(
    health_calls: tuple[list[tuple[object, ...]], list[int]],
    tmp_path: Path,
) -> None:
    calls, _codes = health_calls
    lines = []
    code = inspection_module.run_resource_health_checks(
        tmp_path,
        packs_root="packs",
        emit=lines.append,
    )
    assert code == 0
    assert calls == [
        (
            "registry",
            tmp_path,
            RegistryRequest(
                packs_root="packs",
                registry=str(defaults.DEFAULT_REGISTRY_PATH),
                lock=str(defaults.DEFAULT_LOCK_PATH),
                release=defaults.DEFAULT_RELEASE,
                check=True,
            ),
        ),
        ("schema", tmp_path),
        ("uris", tmp_path),
        ("locations", tmp_path),
    ]
    assert lines == [
        "Running registry check...",
        "Running schema check...",
        "Running uris check...",
        "Running locations check...",
        "Resource health check passed.",
    ]
    assert list(tmp_path.iterdir()) == []


def test_run_resource_health_checks_stops_on_first_failure(
    health_calls: tuple[list[tuple[object, ...]], list[int]],
    tmp_path: Path,
) -> None:
    calls, codes = health_calls
    codes[1] = 3
    lines = []
    code = inspection_module.run_resource_health_checks(
        tmp_path,
        packs_root="packs",
        emit=lines.append,
    )
    assert code == 3
    assert [call[:2] for call in calls] == [("registry", tmp_path), ("schema", tmp_path)]
    assert lines[-1] == "FAILED: schema check"


def test_resource_audit_reads_the_default_log_under_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages: list[str] = []
    monkeypatch.setattr(inspection_module, "emit_line", messages.append)
    log = tmp_path / "build" / "runtime" / "work" / "resources" / "audit.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text(json.dumps({"kind": "used"}) + "\n")
    assert inspection_module.run_resource_audit(tmp_path, path=None, group_by="KIND", top=1) == 0
    assert messages[-1].split() == ["used", ":", "1"]


def test_resource_audit_reads_groups_without_rewriting_original(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages = []
    monkeypatch.setattr(inspection_module, "emit_line", messages.append)
    path = tmp_path / "audit.jsonl"
    assert (
        inspection_module.run_resource_audit(tmp_path, path="audit.jsonl", group_by="KIND", top=1)
        == 1
    )
    path.write_text("\n")
    assert (
        inspection_module.run_resource_audit(tmp_path, path="audit.jsonl", group_by="KIND", top=1)
        == 0
    )
    assert messages[-1] == "Audit file is empty."
    path.write_text(
        "\n" + "\n".join(json.dumps(row) for row in [{"kind": "used"}, {}, {"kind": "used"}]) + "\n"
    )
    before = path.read_bytes()
    assert (
        inspection_module.run_resource_audit(tmp_path, path="audit.jsonl", group_by="KIND", top=1)
        == 0
    )
    assert messages[-2] == "Resource Audit (total=3, group_by=kind):"
    assert messages[-1].split() == ["used", ":", "2"]
    assert path.read_bytes() == before
    monkeypatch.setattr(inspection_module, "run_resource_health_checks", lambda *_, **__: 7)
    assert inspection_module.run_resource_health(tmp_path, packs_root="packs") == 7


def test_resource_audit_renders_null_and_non_scalar_values_as_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages: list[str] = []
    monkeypatch.setattr(inspection_module, "emit_line", messages.append)
    path = tmp_path / "audit.jsonl"
    rows = [{"kind": "used"}, {"kind": None}, {}, {"kind": ["x"]}, {"kind": 0}, {"kind": False}]
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")

    code = inspection_module.run_resource_audit(
        tmp_path, path="audit.jsonl", group_by="KIND", top=10
    )

    assert code == 0
    rendered = [" ".join(line.split()) for line in messages[1:]]
    assert "unknown : 2" in rendered
    assert "used : 1" in rendered
    assert "0 : 1" in rendered
    assert "False : 1" in rendered
    assert "['x'] : 1" in rendered

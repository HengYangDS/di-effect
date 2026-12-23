"""Tests for the orchestrator code locations under ``examples/data_platform/stacks``."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType

import pytest

from di_effect_orchestration.runtime.providers.dependencies import provider_available
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT
from examples.data_platform.stacks.dolphinscheduler import quant_daily_export
from examples.data_platform.stacks.dolphinscheduler import quant_daily_register
from examples.data_platform.stacks.prefect import quant_daily_flow
from tests._factories import repository_root
from tests._namespace import module_double

# ============================================================================
# Test Data
# ============================================================================

_AIRFLOW_CODE_LOCATION = Path("examples/data_platform/stacks/airflow")
_DAGSTER_CODE_LOCATION = Path("examples/data_platform/stacks/dagster")
_PREFECT_CODE_LOCATION = Path("examples/data_platform/stacks/prefect")
_DOLPHINSCHEDULER_CODE_LOCATION = Path("examples/data_platform/stacks/dolphinscheduler")
_STACK_CODE_LOCATIONS = (
    _AIRFLOW_CODE_LOCATION,
    _DAGSTER_CODE_LOCATION,
    _PREFECT_CODE_LOCATION,
    _DOLPHINSCHEDULER_CODE_LOCATION,
)
_AIRFLOW_DAG_MODULES = (
    "examples.data_platform.stacks.airflow.hot_path_reconcile.dag",
    "examples.data_platform.stacks.airflow.quant_daily.dag",
)
_DAGSTER_REPOSITORY_MODULE = "examples.data_platform.stacks.dagster.repository"
_QUANT_DAILY_PROJECTIONS = "examples.data_platform.quant._daily_factor_pipeline._projections"
_HOT_PATH_PROJECTIONS = "examples.data_platform.hot_path._projections"
_ARCHIVE_PROJECTIONS = "examples.data_platform.archive._projections"
_LAKEHOUSE_PROJECTIONS = "examples.data_platform.lakehouse._projections"
_RESEARCH_PROJECTIONS = "examples.data_platform.research._projections"
_COMPARE_PROJECTIONS = "examples.data_platform.compare._projections"
_DATA_MAP_PATH = Path("build/runtime/work/examples/hot_path/data_map.json")
_SHARED_FORBIDDEN_TOKENS = ("from di_effect_data.pipeline.dsl.steps import", "@step(")
_FORBIDDEN_PROVIDER_TOKENS = {
    _AIRFLOW_CODE_LOCATION: (
        "from airflow import",
        "import airflow",
        "PythonOperator",
        "AirflowAdapter(",
        "airflow.providers.",
        "python_callable",
        "_task_factory",
    ),
    _DAGSTER_CODE_LOCATION: (
        "from dagster import",
        "import dagster",
        "DagsterAdapter(",
        "GraphDefinition",
        "DependencyDefinition",
    ),
    _PREFECT_CODE_LOCATION: ("from prefect import", "import prefect", "PrefectAdapter(", "@flow"),
    _DOLPHINSCHEDULER_CODE_LOCATION: (
        "from pydolphinscheduler",
        "import pydolphinscheduler",
        "DolphinSchedulerAdapter(",
        "urllib.request",
    ),
}
_DOLPHINSCHEDULER_ENV = {
    "DOLPHINSCHEDULER_BASE_URL": "http://ds.local/",
    "DOLPHINSCHEDULER_USER": "admin",
    "DOLPHINSCHEDULER_PASSWORD": "secret",
    "DOLPHINSCHEDULER_PROJECT": "demo_project",
    "DOLPHINSCHEDULER_AUTO_START": "false",
}


class _FakeBundle:
    """Projection bundle double that records the requested projection name."""

    def __init__(self, projections: dict[str, object], calls: dict[str, object]) -> None:
        self._projections = projections
        self._calls = calls

    def projection(self, name: str) -> object:
        """Return the named projection and record the lookup."""
        self._calls["projection_name"] = name
        return self._projections[name]


class _FakeControlClient:
    """``DolphinSchedulerControlClient`` double that records the registration call."""

    calls: list[dict[str, object]] = []

    def __init__(self, *, base_url: str, username: str, password: str) -> None:
        self.base_url = base_url
        self.username = username
        self.password = password

    def register_definition(self, **kwargs: object) -> dict[str, object]:
        """Record the call and return the control client's summary shape."""
        self.calls.append({"base_url": self.base_url, "username": self.username, **kwargs})
        return {
            "definition_name": kwargs["process_name"],
            "project_code": 7,
            "process_code": 42,
            "start": {"code": 0, "msg": "success"} if kwargs["auto_start"] else None,
        }


class _FakeDefinitions:
    """Dagster ``Definitions`` double that merges jobs and schedules in order."""

    def __init__(self, jobs: list[object], schedules: list[object]) -> None:
        self.jobs = jobs
        self.schedules = schedules

    @classmethod
    def merge(cls, *definitions: _FakeDefinitions) -> _FakeDefinitions:
        """Return one double holding every job and schedule of the inputs."""
        return cls(
            jobs=[job for definition in definitions for job in definition.jobs],
            schedules=[item for definition in definitions for item in definition.schedules],
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _module_origin(module_name: str) -> Path | None:
    """Return the source file of an importable module, or ``None`` when it does not resolve."""
    try:
        spec = importlib.util.find_spec(module_name)
    except ModuleNotFoundError:
        return None
    if spec is None or spec.origin is None:
        return None
    return Path(spec.origin).resolve()


def _import_fresh(module_name: str) -> ModuleType:
    """Execute a module anew and leave no cached instance behind."""
    sys.modules.pop(module_name, None)
    try:
        return importlib.import_module(module_name)
    finally:
        sys.modules.pop(module_name, None)


def _code_location_sources(code_location: Path) -> list[Path]:
    """Return the non-package Python files of one stack code location."""
    sources = sorted(
        path
        for path in (repository_root() / code_location).rglob("*.py")
        if path.name != "__init__.py"
    )
    assert sources, code_location
    return sources


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _clear_output_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    monkeypatch.delenv("COLUMNS", raising=False)


# ============================================================================
# Tests
# ============================================================================


def test_airflow_code_location_holds_exactly_the_dag_modules() -> None:
    dags_folder = repository_root() / _AIRFLOW_CODE_LOCATION

    assert dags_folder.is_dir()
    assert sorted(dags_folder.rglob("dag.py")) == [
        _module_origin(module_name) for module_name in _AIRFLOW_DAG_MODULES
    ]


def test_dagster_repository_module_is_the_examples_code_location() -> None:
    root = repository_root()

    assert _module_origin(_DAGSTER_REPOSITORY_MODULE) == (
        root / _DAGSTER_CODE_LOCATION / "repository.py"
    )


def test_airflow_quant_daily_dag_builds_through_projection_bundle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: dict[str, object] = {}

    def _build_quant_daily_airflow_projection_bundle(**kwargs: object) -> _FakeBundle:
        calls["build_kwargs"] = dict(kwargs)
        return _FakeBundle({"dag": {"dag_id": "quant_daily"}}, calls)

    monkeypatch.setitem(
        sys.modules,
        _QUANT_DAILY_PROJECTIONS,
        module_double(
            _QUANT_DAILY_PROJECTIONS,
            build_quant_daily_airflow_projection_bundle=(
                _build_quant_daily_airflow_projection_bundle
            ),
        ),
    )

    module = _import_fresh("examples.data_platform.stacks.airflow.quant_daily.dag")

    assert module.dag == {"dag_id": "quant_daily"}
    assert calls == {"build_kwargs": {}, "projection_name": "dag"}


def test_airflow_hot_path_reconcile_dag_builds_through_projection_bundle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: dict[str, object] = {}

    def _build_hot_path_reconcile_airflow_projection_bundle(**kwargs: object) -> _FakeBundle:
        calls["build_kwargs"] = dict(kwargs)
        return _FakeBundle({"dag": {"dag_id": "hot_path_reconcile"}}, calls)

    monkeypatch.setitem(
        sys.modules,
        _HOT_PATH_PROJECTIONS,
        module_double(
            _HOT_PATH_PROJECTIONS,
            build_hot_path_reconcile_airflow_projection_bundle=(
                _build_hot_path_reconcile_airflow_projection_bundle
            ),
        ),
    )

    module = _import_fresh("examples.data_platform.stacks.airflow.hot_path_reconcile.dag")

    assert module.dag == {"dag_id": "hot_path_reconcile"}
    assert calls == {
        "build_kwargs": {"data_map_path": repository_root() / _DATA_MAP_PATH},
        "projection_name": "dag",
    }


def test_dagster_repository_builds_definitions_through_projection_bundles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    build_calls: dict[str, dict[str, object]] = {}

    def _build_quant_daily_dagster_projection_bundle(**kwargs: object) -> _FakeBundle:
        build_calls["quant_daily"] = dict(kwargs)
        definitions = _FakeDefinitions(["quant_daily_demo"], ["quant_daily_demo_schedule"])
        return _FakeBundle({"definitions": definitions}, {})

    def _build_hot_path_l1_skeleton_dagster_projection_bundle(**kwargs: object) -> _FakeBundle:
        build_calls["hot_path"] = dict(kwargs)
        definitions = _FakeDefinitions(["hot_path_l1_skeleton"], ["hot_path_l1_skeleton_schedule"])
        return _FakeBundle({"definitions": definitions}, {})

    monkeypatch.setitem(
        sys.modules,
        _QUANT_DAILY_PROJECTIONS,
        module_double(
            _QUANT_DAILY_PROJECTIONS,
            build_quant_daily_dagster_projection_bundle=(
                _build_quant_daily_dagster_projection_bundle
            ),
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        _HOT_PATH_PROJECTIONS,
        module_double(
            _HOT_PATH_PROJECTIONS,
            build_hot_path_l1_skeleton_dagster_projection_bundle=(
                _build_hot_path_l1_skeleton_dagster_projection_bundle
            ),
        ),
    )

    def _build_archive_dagster_projection_bundle() -> _FakeBundle:
        build_calls["archive"] = {}
        definitions = _FakeDefinitions(
            ["archive_bars_reconcile"], ["archive_bars_reconcile_schedule"]
        )
        return _FakeBundle({"definitions": definitions}, {})

    monkeypatch.setitem(
        sys.modules,
        _ARCHIVE_PROJECTIONS,
        module_double(
            _ARCHIVE_PROJECTIONS,
            build_archive_dagster_projection_bundle=_build_archive_dagster_projection_bundle,
        ),
    )

    def _build_lake_export_dagster_projection_bundle() -> _FakeBundle:
        build_calls["lakehouse"] = {}
        definitions = _FakeDefinitions(["lake_bars_export"], ["lake_bars_export_schedule"])
        return _FakeBundle({"definitions": definitions}, {})

    monkeypatch.setitem(
        sys.modules,
        _LAKEHOUSE_PROJECTIONS,
        module_double(
            _LAKEHOUSE_PROJECTIONS,
            build_lake_export_dagster_projection_bundle=(
                _build_lake_export_dagster_projection_bundle
            ),
        ),
    )

    def _build_research_dagster_projection_bundle() -> _FakeBundle:
        build_calls["research"] = {}
        definitions = _FakeDefinitions(["research_bar_factors"], ["research_bar_factors_schedule"])
        return _FakeBundle({"definitions": definitions}, {})

    monkeypatch.setitem(
        sys.modules,
        _RESEARCH_PROJECTIONS,
        module_double(
            _RESEARCH_PROJECTIONS,
            build_research_dagster_projection_bundle=_build_research_dagster_projection_bundle,
        ),
    )

    def _build_compare_dagster_projection_bundle() -> _FakeBundle:
        build_calls["compare"] = {}
        definitions = _FakeDefinitions(
            ["daily_two_source_compare"], ["daily_two_source_compare_schedule"]
        )
        return _FakeBundle({"definitions": definitions}, {})

    monkeypatch.setitem(
        sys.modules,
        _COMPARE_PROJECTIONS,
        module_double(
            _COMPARE_PROJECTIONS,
            build_compare_dagster_projection_bundle=_build_compare_dagster_projection_bundle,
        ),
    )

    module = _import_fresh(_DAGSTER_REPOSITORY_MODULE)

    assert build_calls == {
        "quant_daily": {
            "checkpoint_path": Path("snapshot_checkpoint.json"),
            "trade_date": "2026-01-02",
        },
        "hot_path": {"data_map_path": repository_root() / _DATA_MAP_PATH},
        "archive": {},
        "lakehouse": {},
        "research": {},
        "compare": {},
    }
    assert module.defs.jobs == [
        "quant_daily_demo",
        "hot_path_l1_skeleton",
        "archive_bars_reconcile",
        "lake_bars_export",
        "research_bar_factors",
        "daily_two_source_compare",
    ]
    assert module.defs.schedules == [
        "quant_daily_demo_schedule",
        "hot_path_l1_skeleton_schedule",
        "archive_bars_reconcile_schedule",
        "lake_bars_export_schedule",
        "research_bar_factors_schedule",
        "daily_two_source_compare_schedule",
    ]


@pytest.mark.parametrize("code_location", _STACK_CODE_LOCATIONS)
def test_stack_code_locations_do_not_hand_roll_provider_primitives(code_location: Path) -> None:
    root = repository_root()
    forbidden = (*_FORBIDDEN_PROVIDER_TOKENS[code_location], *_SHARED_FORBIDDEN_TOKENS)

    offenders = [
        path.relative_to(root).as_posix()
        for path in _code_location_sources(code_location)
        if any(token in path.read_text(encoding="utf-8") for token in forbidden)
    ]

    assert offenders == []


@pytest.mark.parametrize("code_location", _STACK_CODE_LOCATIONS)
def test_stack_code_locations_delegate_through_compiled_projection_surfaces(
    code_location: Path,
) -> None:
    for path in _code_location_sources(code_location):
        text = path.read_text(encoding="utf-8")

        assert "compiled_source(" in text or "_projection_bundle(" in text
        assert ".export(spec" not in text


@pytest.mark.parametrize(
    "module",
    [quant_daily_flow, quant_daily_export, quant_daily_register],
    ids=["prefect-flow", "dolphinscheduler-export", "dolphinscheduler-register"],
)
def test_restored_stack_operations_expose_help_through_module_main(module: ModuleType) -> None:
    with pytest.raises(SystemExit) as exit_info:
        module.main(["--help"])

    assert exit_info.value.code == 0


def test_prefect_code_location_imports_and_deploys_without_the_prefect_sdk(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # The Prefect SDK is not an installed dependency of the test environments; the flow projection
    # is skipped at import and only ``run`` needs it. ``deploy`` works from the compiled plan alone.
    if provider_available(PROVIDER_PREFECT):
        pytest.skip("the Prefect SDK is installed; the flow projection is built")
    monkeypatch.setenv("COLUMNS", "500")
    output = tmp_path / "registration.json"

    assert quant_daily_flow.main(["deploy", "--output", str(output)]) == 0
    assert quant_daily_flow.main(["run"]) == 1

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert (
        payload["deployment"]["flow_name"] == quant_daily_flow.quant_daily_deployment["flow_name"]
    )
    assert isinstance(quant_daily_flow.quant_daily_deployment_registration, Mapping)
    captured = capsys.readouterr()
    assert captured.out == f"quant_daily_flow deploy: ok\n  output : {output}\n"
    error = json.loads(captured.err)
    assert error["level"] == "error"
    assert error["command"] == "quant_daily_flow run"
    assert error["message"].startswith("quant_daily_flow run failed: ")
    assert "prefect package is required" in error["message"]


def test_dolphinscheduler_export_writes_definition_or_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("COLUMNS", "500")
    definition_path = tmp_path / "definition.json"
    payload_path = tmp_path / "payload.json"

    assert quant_daily_export.main(["--output", str(definition_path)]) == 0
    assert (
        quant_daily_export.main(
            [
                "--output",
                str(payload_path),
                "--base-url",
                "http://ds.local",
                "--project-code",
                "42",
                "--token",
                "token",
            ]
        )
        == 0
    )

    definition = json.loads(definition_path.read_text(encoding="utf-8"))
    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    assert definition["name"] == "a_share_daily_e2e"
    assert set(payload) >= {"endpoint", "headers", "payload"}
    captured = capsys.readouterr()
    assert captured.out == (
        f"quant_daily_export: ok\n  output : {definition_path}\n"
        f"quant_daily_export: ok\n  output : {payload_path}\n"
    )
    assert captured.err == ""


def test_dolphinscheduler_register_publishes_through_the_control_client(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _FakeControlClient.calls.clear()
    for key, value in _DOLPHINSCHEDULER_ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("COLUMNS", "500")
    monkeypatch.setattr(quant_daily_register, "DolphinSchedulerControlClient", _FakeControlClient)

    assert quant_daily_register.main([]) == 0

    (call,) = _FakeControlClient.calls
    assert call["base_url"] == "http://ds.local"
    assert call["project_name"] == "demo_project"
    assert call["process_name"] == "a_share_daily_e2e"
    assert call["auto_start"] is False
    assert call["definition"]["name"] == "a_share_daily_e2e"
    captured = capsys.readouterr()
    assert captured.out == (
        "quant_daily_register: ok\n"
        "  definition_name : a_share_daily_e2e\n"
        "  process_code    : 42\n"
        "  project_code    : 7\n"
        "  start           : -\n"
    )
    assert captured.err == ""


def test_dolphinscheduler_register_refuses_without_its_connection_environment(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DOLPHINSCHEDULER_BASE_URL", raising=False)

    assert quant_daily_register.main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    error = json.loads(captured.err)
    assert error["level"] == "error"
    assert error["command"] == "quant_daily_register"
    assert error["message"].startswith("quant_daily_register failed: ")
    assert "DOLPHINSCHEDULER_BASE_URL" in error["message"]

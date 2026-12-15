"""Pytest configuration for di-effect."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import importlib.util
import os
import platform
import sqlite3
import sys
import time
import warnings
from pathlib import Path

import pytest

import tests._pytest_reporting_helpers as _report_helpers
import tests._pytest_selection_helpers as _selection_helpers
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from tests._allure import dynamic_epic
from tests._allure import dynamic_feature
from tests._allure import dynamic_label
from tests._allure import dynamic_parent_suite
from tests._allure import dynamic_story
from tests._allure import dynamic_sub_suite
from tests._allure import dynamic_suite
from tests._allure import dynamic_tag
from tests._factories import adapter_context_factory as adapter_context_factory_source
from tests._factories import pipeline_spec_factory as pipeline_spec_factory_source
from tests._factories import run_context_factory as run_context_factory_source
from tests._factories import step_spec_factory as step_spec_factory_source
from tests._json import write_json_document_file
from tests._namespace import module_double
from tests._pytest_reporting_helpers import _ALLURE_REPORT_ENV
from tests._pytest_reporting_helpers import _ALLURE_RESULTS_ENV
from tests._pytest_reporting_helpers import _COVERAGE_JSON_ENV
from tests._pytest_reporting_helpers import _COVERAGE_XML_ENV
from tests._pytest_reporting_helpers import _JUNIT_XML_ENV
from tests._pytest_reporting_helpers import _attach_failure_artifacts
from tests._pytest_reporting_helpers import _choose_outcome
from tests._pytest_reporting_helpers import _collect_git_info
from tests._pytest_reporting_helpers import _finalize_report
from tests._pytest_reporting_helpers import _format_timestamp
from tests._pytest_reporting_helpers import _is_xdist_worker
from tests._pytest_reporting_helpers import _report_outcome_for
from tests._pytest_reporting_helpers import _resolve_report_state
from tests._pytest_reporting_helpers import _resolve_run_targets
from tests._pytest_selection_helpers import _apply_layer_markers
from tests._pytest_selection_helpers import _get_item_metadata
from tests._pytest_selection_helpers import _has_allure_label
from tests._pytest_selection_helpers import _marker_values
from tests._pytest_selection_helpers import _should_deselect_item
from tests._pytest_selection_helpers import _truthy_env
from tests._pytest_selection_helpers import _update_collection_state
from tests._reporting import render_report_markdown
from tests._snapshots import Snapshot

# ============================================================================
# Test Data
# ============================================================================

ROOT = Path(__file__).resolve().parents[1]
ROOT_VALUE = str(ROOT)
if ROOT_VALUE not in sys.path:
    sys.path.insert(0, ROOT_VALUE)
pytest_plugins = ["di_effect_test.fixtures"]
_REPORT_ENV = _report_helpers._REPORT_ENV
_REPORT_DIR_ENV = _report_helpers._REPORT_DIR_ENV
_REPORT_NAME_ENV = _report_helpers._REPORT_NAME_ENV
_HYPOTHESIS_DIR_ENV = "DI_EFFECT_HYPOTHESIS_DIR"
_HYPOTHESIS_PROFILE = "di-effect"
_empty_outcomes = _report_helpers._empty_outcomes
_resolve_report_dir = _report_helpers._resolve_report_dir
_init_label_audit = _selection_helpers._init_label_audit
_SQLITE_CONNECTIONS: list[sqlite3.Connection] = []
sqlite_connect_source = sqlite3.connect

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def temp_path(tmp_path: Path) -> object:
    return tmp_path


@pytest.fixture
def run_context_factory() -> object:
    return run_context_factory_source


@pytest.fixture
def adapter_context_factory() -> object:
    return adapter_context_factory_source


@pytest.fixture
def step_spec_factory() -> object:
    return step_spec_factory_source


@pytest.fixture
def pipeline_spec_factory() -> object:
    return pipeline_spec_factory_source


@pytest.fixture
def snapshot(request: pytest.FixtureRequest) -> object:
    return Snapshot(request).assert_match


@pytest.fixture(autouse=True)
def _isolate_control_plane_changed_scope_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep unit tests hermetic under ambient CLI and governance bindings."""
    monkeypatch.delenv("DI_EFFECT_LOG_JSON", raising=False)
    monkeypatch.delenv("DI_EFFECT_GOVERNANCE_FACTS_MANIFEST", raising=False)
    monkeypatch.delenv("DI_EFFECT_CHANGED_SCOPE_AUTHORITY", raising=False)
    monkeypatch.delenv("DI_EFFECT_REPO_ROOT", raising=False)


# ============================================================================
# Private Helpers
# ============================================================================


def _track_sqlite_connect(*args: object, **kwargs: object) -> object:
    """Return track SQLite connect."""
    conn = sqlite_connect_source(*args, **kwargs)
    _SQLITE_CONNECTIONS.append(conn)
    return conn


def _install_dolphindb_stub() -> None:
    """Return install dolphindb stub."""
    if importlib.util.find_spec("dolphindb") is not None:
        return
    module = module_double("dolphindb")

    class _Session:
        def connect(self, *_args: object, **_kwargs: object) -> None:
            return None

        def close(self) -> None:
            return None

    def session() -> object:
        return _Session()

    module.Session = _Session
    module.session = session
    sys.modules["dolphindb"] = module


def _install_kafka_stub() -> None:
    """Return install kafka stub."""
    if importlib.util.find_spec("kafka") is not None:
        return

    module = module_double("kafka")

    class KafkaConsumer:
        def __init__(self, *topics: object, **kwargs: object) -> None:
            self.topics = tuple(topics)
            self.kwargs = kwargs

        def close(self) -> None:
            return None

    class KafkaProducer:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        def close(self) -> None:
            return None

    module.KafkaConsumer = KafkaConsumer
    module.KafkaProducer = KafkaProducer
    sys.modules["kafka"] = module


def _stop_child_bytecode() -> None:
    """Stop bytecode writes in the child interpreters that tests start.

    It runs before collection, so it also reaches children started while modules are imported. A
    child started with ``-I`` ignores ``PYTHONDONTWRITEBYTECODE`` and passes ``-B`` on its own
    command line.
    """
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def _configure_hypothesis_database() -> None:
    """Configure hypothesis database."""
    base = get_env(_HYPOTHESIS_DIR_ENV, default=None)
    if not base:
        base = str(ROOT / "build" / "runtime" / "tool-cache" / "hypothesis")
    try:
        from hypothesis import database
        from hypothesis import settings
    except ImportError:
        return
    database_cls = getattr(database, "DirectoryBasedExampleDatabase", None)
    if database_cls is None:
        return
    path = Path(base)
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    with contextlib.suppress(AttributeError, OSError, RuntimeError, TypeError, ValueError):
        settings.register_profile(
            _HYPOTHESIS_PROFILE,
            parent=settings.default,
            database=database_cls(str(path)),
        )
    if not get_env("HYPOTHESIS_PROFILE", default=None):
        try:
            settings.load_profile(_HYPOTHESIS_PROFILE)
        except AttributeError, OSError, RuntimeError, TypeError, ValueError:
            return


def _bootstrap_environment() -> None:
    """Bootstrap environment."""
    warnings.filterwarnings(
        "once",
        category=DeprecationWarning,
        module=r"pytest_asyncio(\.|$)",
    )
    sqlite3.connect = _track_sqlite_connect
    sqlite3.dbapi2.connect = _track_sqlite_connect
    _install_dolphindb_stub()
    _install_kafka_stub()
    _stop_child_bytecode()
    _configure_hypothesis_database()


def pytest_configure(config: object) -> None:
    _bootstrap_environment()


def pytest_addoption(parser: object) -> None:
    parser.addini(
        "asyncio_default_fixture_loop_scope",
        "Default event loop scope for pytest-asyncio fixtures.",
        default="function",
    )


def pytest_collection_modifyitems(config: object, items: object) -> None:
    state = _resolve_report_state(config)
    enable_property = _truthy_env("DI_EFFECT_PROPERTY_TESTS")
    deselected = []
    selected = []
    for item in items:
        if _should_deselect_item(item, enable_property=enable_property):
            deselected.append(item)
        else:
            selected.append(item)
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected

    _update_collection_state(state, items, deselected)
    _apply_layer_markers(items)


def pytest_runtest_setup(item: object) -> None:
    meta = _get_item_metadata(item)
    layer_key = meta.get("layer")
    if not layer_key:
        return
    layer = "E2E" if layer_key == "e2e" else layer_key.capitalize()
    component = meta.get("component")
    module_name = meta.get("module")
    feature_name = component or module_name

    dynamic_parent_suite(layer)
    dynamic_label("layer", layer_key)
    dynamic_tag(layer_key)
    if not _has_allure_label(item, "epic"):
        dynamic_epic(layer)
    if not _has_allure_label(item, "feature"):
        dynamic_feature(feature_name)

    if component:
        dynamic_suite(component)
        dynamic_sub_suite(module_name)
        dynamic_label("component", component)
        if not _has_allure_label(item, "story"):
            dynamic_story(module_name)
    else:
        dynamic_suite(module_name)
    dynamic_label("module", module_name)

    for marker_name in ("property", "slow"):
        if item.get_closest_marker(marker_name):
            dynamic_tag(marker_name)

    requires_env = _marker_values(item.get_closest_marker("requires_env"), "names")
    if requires_env:
        dynamic_label("requires_env", ",".join(requires_env))
        dynamic_tag("requires_env")

    requires_optional = _marker_values(item.get_closest_marker("requires_optional"), "modules")
    if requires_optional:
        dynamic_label("requires_optional", ",".join(requires_optional))
        dynamic_tag("requires_optional")


def pytest_sessionstart(session: object) -> None:
    state = _resolve_report_state(session.config)
    if state is None:
        return
    if state.get("_start_ts") is not None:
        return
    start_ts = time.time()
    state["_start_ts"] = start_ts
    run = {
        "start": _format_timestamp(start_ts),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "host": platform.node(),
        "cwd": str(ROOT),
        "pid": os.getpid(),
        "ci": "true" if get_env_bool("CI", default=False) else "false",
    }
    git_info = _collect_git_info()
    if git_info:
        run["git"] = git_info
    targets = _resolve_run_targets(session.config)
    if targets:
        run["targets"] = targets
    state["run"] = run

    artifacts = {}
    allure_results = get_env(_ALLURE_RESULTS_ENV, default=None)
    if allure_results:
        artifacts["allure_results_dir"] = allure_results
    allure_report = get_env(_ALLURE_REPORT_ENV, default=None)
    if allure_report:
        artifacts["allure_report_dir"] = allure_report
    junit_xml = get_env(_JUNIT_XML_ENV, default=None)
    if junit_xml:
        artifacts["junit_xml"] = junit_xml
    coverage_xml = get_env(_COVERAGE_XML_ENV, default=None)
    if coverage_xml:
        artifacts["coverage_xml"] = coverage_xml
    coverage_json = get_env(_COVERAGE_JSON_ENV, default=None)
    if coverage_json:
        artifacts["coverage_json"] = coverage_json
    state["artifacts"] = artifacts


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: object, call: object) -> None:
    outcome = yield
    report = outcome.get_result()
    state = _resolve_report_state(item.config)
    if state is None:
        return
    node_outcomes = state.get("_node_outcomes", {})
    node_state = node_outcomes.setdefault(report.nodeid, {"outcome": None, "duration_s": None})

    if report.when == "call":
        outcome_label = _report_outcome_for(report)
        node_state["outcome"] = _choose_outcome(node_state.get("outcome"), outcome_label)
        node_state["duration_s"] = report.duration
    elif report.when == "setup":
        if report.outcome == "failed":
            node_state["outcome"] = _choose_outcome(node_state.get("outcome"), "error")
        elif report.outcome == "skipped":
            outcome_label = _report_outcome_for(report)
            node_state["outcome"] = _choose_outcome(node_state.get("outcome"), outcome_label)
    elif report.when == "teardown" and report.outcome == "failed":
        node_state["outcome"] = _choose_outcome(node_state.get("outcome"), "error")

    node_outcomes[report.nodeid] = node_state
    state["_node_outcomes"] = node_outcomes

    if report.outcome == "failed" and not getattr(report, "wasxfail", False):
        _attach_failure_artifacts(item, report)


def pytest_terminal_summary(terminalreporter: object, exitstatus: object, config: object) -> None:
    state = _resolve_report_state(config)
    if state is None or state.get("_written"):
        return
    warnings_list = terminalreporter.stats.get("warnings", [])
    warning_state = state.get("warnings", {"count": 0, "by_category": {}})
    warning_state["count"] = len(warnings_list)
    category_counts = warning_state.get("by_category", {})
    for warning in warnings_list:
        category = getattr(warning, "category", None)
        if category is None:
            message = getattr(warning, "message", None)
            category = getattr(message, "category", None) if message else None
        name = category.__name__ if category else "Warning"
        category_counts[name] = category_counts.get(name, 0) + 1
    warning_state["by_category"] = category_counts
    state["warnings"] = warning_state

    payload = _finalize_report(state, exitstatus, terminal_stats=terminalreporter.stats)
    report_base = state.get("_report_base")
    if report_base:
        report_base.parent.mkdir(parents=True, exist_ok=True)
        json_path = Path(str(report_base) + ".json")
        md_path = Path(str(report_base) + ".md")
        write_json_document_file(json_path, payload, indent=2, sort_keys=False)
        md_path.write_text(render_report_markdown(payload), encoding="utf-8")
    state["_written"] = True


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node: object, error: object) -> None:
    del error
    state = _resolve_report_state(node.config)
    if state is None:
        return
    workeroutput = getattr(node, "workeroutput", None)
    if not isinstance(workeroutput, dict):
        return
    payload = workeroutput.get("di_effect_report")
    if not isinstance(payload, dict):
        return
    state.setdefault("_worker_reports", []).append(payload)


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: object, exitstatus: object) -> None:
    state = _resolve_report_state(session.config)
    if state is None or state.get("_written"):
        return
    if _is_xdist_worker(session.config):
        payload = _finalize_report(state, exitstatus)
        workeroutput = getattr(session.config, "workeroutput", None)
        if isinstance(workeroutput, dict):
            workeroutput["di_effect_report"] = payload
        state["_written"] = True
        return
    if session.config.pluginmanager.getplugin("terminalreporter"):
        return
    payload = _finalize_report(state, exitstatus)
    report_base = state.get("_report_base")
    if report_base:
        report_base.parent.mkdir(parents=True, exist_ok=True)
        json_path = Path(str(report_base) + ".json")
        md_path = Path(str(report_base) + ".md")
        write_json_document_file(json_path, payload, indent=2, sort_keys=False)
        md_path.write_text(render_report_markdown(payload), encoding="utf-8")
    state["_written"] = True


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config: object) -> None:
    for conn in _SQLITE_CONNECTIONS:
        try:
            conn.close()
        except AttributeError, sqlite3.Error, RuntimeError, TypeError, ValueError:
            continue
    _SQLITE_CONNECTIONS[:] = []

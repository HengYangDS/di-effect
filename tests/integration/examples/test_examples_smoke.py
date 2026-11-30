"""Smoke tests for examples."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys

import pytest

from examples.core.effects.effect_basics import Config
from examples.core.effects.effect_basics import build_url
from examples.data_platform.ingestion._database.constants import KAFKA_BOOTSTRAP
from examples.data_platform.ingestion.connectors.database import build_connector_demo
from examples.data_platform.orchestration._web_flask.runner import app as wsgi_app
from examples.example_catalog import EXAMPLE_CATALOG
from examples.pipeline_dsl.pipeline import build_export
from examples.pipeline_dsl.pipeline import build_mermaid
from examples.pipeline_dsl.pipeline import build_strict_issues
from tests._factories import repository_root
from tests._json import parse_json_document_text

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

# Every cataloged example that runs without a service: the catalog marks spec sources (no
# ``main``) and the opt-in e2e scenario (needs integration services) as not runnable here.
RUNNABLE_EXAMPLE_MODULES = tuple(
    entry.path.removesuffix(".py").replace("/", ".")
    for entry in EXAMPLE_CATALOG
    if entry.proof_kind != "spec-source" and not entry.e2e_opt_in
)

EXAMPLE_RUN_TIMEOUT_SECONDS = 120.0

# ============================================================================
# Private Helpers
# ============================================================================


def _run_wsgi(app: object, environ: object) -> object:
    """Run wsgi."""
    captured = {}

    def start_response(status: object, headers: object) -> None:
        captured["status"] = status
        captured["headers"] = dict(headers)

    body = b"".join(app(environ, start_response))
    return captured["status"], captured["headers"], body


# ============================================================================
# Tests
# ============================================================================


def test_runnable_example_catalog_covers_every_service_free_example() -> None:
    assert len(RUNNABLE_EXAMPLE_MODULES) == 42
    assert "examples.data_platform.quant.daily_factor_pipeline" not in RUNNABLE_EXAMPLE_MODULES
    assert "examples.data_platform.hot_path.pipeline" not in RUNNABLE_EXAMPLE_MODULES


@pytest.mark.parametrize("module_name", RUNNABLE_EXAMPLE_MODULES)
def test_runnable_example_exits_zero_through_module_form(module_name: str) -> None:
    completed = subprocess.run(
        [sys.executable, "-B", "-m", module_name],
        cwd=repository_root(),
        capture_output=True,
        encoding="utf-8",
        timeout=EXAMPLE_RUN_TIMEOUT_SECONDS,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr


def test_pipeline_export() -> None:
    payload = build_export()
    assert payload["name"] == "a_share_daily_etl"
    assert payload["order"] == ("extract", "transform")
    assert payload["edges"] == (("extract", "transform"),)


def test_pipeline_strict_issues_returns_list() -> None:
    issues = build_strict_issues()
    assert isinstance(issues, list)


def test_pipeline_mermaid_export() -> None:
    diagram = build_mermaid()
    assert diagram.splitlines()[0] == "flowchart TD"
    assert "extract_bars --> compute_factors" in diagram


def test_effect_example_builds_url() -> None:
    effect = build_url("key123")
    result = effect.run(Config(api_key="key123", timeout=1))
    assert result.is_success()
    assert result.value.endswith("key=key123")


def test_connector_example() -> None:
    payload = build_connector_demo()
    assert payload["postgres"][0] == "postgres"
    assert payload["mysql"][0] == "mysql"
    assert payload["mssql"][0] == "mssql"
    assert payload["redis"][0] == "redis"
    assert payload["duckdb"][0] == "duckdb"
    assert payload["kafka_consumer"].topics == ("market_ticks",)
    assert payload["kafka_producer"].kwargs["bootstrap_servers"] == KAFKA_BOOTSTRAP
    assert payload["rabbitmq"].params.url.startswith("amqp://")


def test_wsgi_example_health_endpoint() -> None:
    status, headers, body = _run_wsgi(
        wsgi_app,
        {
            "PATH_INFO": "/health",
            "REQUEST_METHOD": "GET",
        },
    )
    assert status.startswith("200")
    assert headers["Content-Type"] == "application/json"
    payload = parse_json_document_text(body.decode("utf-8"))
    assert payload == {"status": "ok"}


def test_wsgi_example_root_endpoint() -> None:
    status, headers, body = _run_wsgi(
        wsgi_app,
        {
            "PATH_INFO": "/",
            "REQUEST_METHOD": "GET",
            "HTTP_X_REQUEST_ID": "req-123",
            "HTTP_X_USER_ID": "user-1",
            "HTTP_X_TRACE_ID": "trace-9",
        },
    )
    assert status.startswith("200")
    assert headers["Content-Type"] == "application/json"
    payload = parse_json_document_text(body.decode("utf-8"))
    assert payload["request_id"] == "req-123"
    assert payload["user_id"] == "user-1"
    assert payload["trace_id"] == "trace-9"
    assert payload["universe"] == "a_share"
    assert payload["service"] == "factor_api"
    assert payload["metadata"] == {}


def test_injector_providers_singleton_vs_transient() -> None:
    """Test factory pattern with different scopes."""
    from di_effect_core.injector.variants.core import Injector
    from di_effect_core.registry.scope import Scope

    class Cache:
        def __init__(self, max_size: int) -> None:
            self.max_size = max_size

    def provide_cache() -> Cache:
        return Cache(max_size=500)

    # Test SINGLETON scope
    injector_singleton = Injector()
    injector_singleton.register(Cache, factory=provide_cache, scope=Scope.SINGLETON)

    cache1 = injector_singleton.resolve(Cache)
    cache2 = injector_singleton.resolve(Cache)
    assert cache1 is cache2  # Same instance
    assert cache1.max_size == 500

    # Test TRANSIENT scope
    injector_transient = Injector()
    injector_transient.register(Cache, factory=provide_cache, scope=Scope.TRANSIENT)

    cache3 = injector_transient.resolve(Cache)
    cache4 = injector_transient.resolve(Cache)
    assert cache3 is not cache4  # Different instances
    assert cache3.max_size == 500
    assert cache4.max_size == 500


def test_factory_pattern_with_lambda() -> None:
    """Test factory pattern using factory lambda."""
    from typing import Protocol

    from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
    from di_effect_core.injector.variants.core import Injector
    from di_effect_core.markers.injection import Inject
    from di_effect_core.registry.scope import Scope

    class Database(Protocol):
        def query(self, sql: str) -> str: ...

    class PostgresConfig:
        def __init__(self) -> None:
            self.connection_string = "postgresql://localhost/test"

    class PostgresDatabase:
        def __init__(self, config: Inject[PostgresConfig]) -> None:
            self.config = config

        def query(self, sql: str) -> str:
            return f"[Postgres] {sql}"

    # Test factory lambda pattern
    injector = Injector()
    injector.register(PostgresConfig, scope=Scope.SINGLETON)
    injector.register(PostgresDatabase, scope=Scope.SINGLETON)
    injector.register(
        Database,
        factory=lambda: injector.resolve(PostgresDatabase),
        scope=Scope.SINGLETON,
    )

    db = injector.resolve(Database)
    sql = build_select_literal_sql("1")
    result = db.query(sql)
    assert result == f"[Postgres] {sql}"

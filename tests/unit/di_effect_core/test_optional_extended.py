"""Extended tests for optional dependency loader."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging
import sys
import threading
from pathlib import Path
from typing import NoReturn

import pytest
from packaging.version import Version

from di_effect_core.exceptions.resolution.optional import DependencyError
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

optional_module = importlib.import_module("di_effect_core.optional.core")

# ============================================================================
# Tests
# ============================================================================


def test_optional_available_module() -> None:
    opt = optional_module.optional("json")
    assert opt.available is True
    assert opt.require() is opt.require()
    assert opt.version is None or isinstance(opt.version, str)


def test_optional_missing_module() -> None:
    opt = optional_module.optional("missing_package_12345")
    assert opt.available is False
    with pytest.raises(DependencyError):
        opt.require()
    with pytest.raises(DependencyError):
        _ = opt.attribute  # type: ignore[attr-defined]


def test_optional_missing_module_includes_import_path() -> None:
    opt = optional_module.optional("missing_package_67890", import_path="missing.pkg.path")
    with pytest.raises(DependencyError) as exc:
        opt.require()
    assert exc.value.context.get("import_path") == "missing.pkg.path"


def test_optional_context_manager_and_feature_error() -> None:
    opt = optional_module.optional("json")
    with opt as module:
        import json

        assert module is json

    missing = optional_module.optional("missing_package_54321")
    with pytest.raises(DependencyError) as exc:
        missing.require("feature-x")
    assert exc.value.context.get("feature") == "feature-x"


def test_optional_version_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(optional_module, "_get_version", lambda _name: Version("0.0.1"))
    opt = optional_module.optional("json", ">=99.0", import_path="json")
    assert opt.available is False
    with pytest.raises(DependencyError):
        opt.require()
    assert "version_mismatch" in repr(opt)


def test_parse_spec_invalid() -> None:
    assert optional_module._parse_spec("invalid[") is None


@pytest.mark.parametrize(
    "module_name", ["di_effect_core.optional.core", "di_effect_core.optional.dependencies"]
)
def test_optional_loader_requires_declared_version_parser(
    monkeypatch: pytest.MonkeyPatch, module_name: str
) -> None:
    """Missing required packaging cannot silently admit every dependency version."""
    module = importlib.import_module(module_name)
    source_path = Path(module.__file__)
    source = compile(source_path.read_text(encoding="utf-8"), str(source_path), "exec")
    for name in (
        "packaging",
        "packaging.requirements",
        "packaging.specifiers",
        "packaging.version",
    ):
        monkeypatch.setitem(sys.modules, name, None)

    with pytest.raises(ModuleNotFoundError, match="packaging"):
        exec(source, {"__name__": module_name})


def test_optional_available_override() -> None:
    stub = TestNamespace(available=False)
    assert optional_module.optional_available(stub, override=True) is True
    assert optional_module.optional_available(stub, override=False) is False


def test_optional_available_fallback() -> None:
    stub = TestNamespace(available=True)
    assert optional_module.optional_available(stub) is True


def test_require_optional_uses_module_override() -> None:
    module = object()
    opt = optional_module.optional("json")
    assert (
        optional_module.require_optional(opt, feature="demo", label="json", module=module) is module
    )


@pytest.mark.parametrize("reject_truthiness", [False, True])
@pytest.mark.parametrize(
    ("module_name", "entrypoint", "injection", "factory", "args", "options"),
    [
        (
            "adapters.database.backends.mysql",
            "create_mysql_connection",
            "module",
            "connect",
            ("host",),
            {},
        ),
        (
            "adapters.database.backends.postgres",
            "create_postgres_connection",
            "module",
            "connect",
            ("dsn",),
            {},
        ),
        (
            "adapters.database.backends.postgres",
            "create_postgres_pool",
            "module",
            "pool.ThreadedConnectionPool",
            ("dsn",),
            {},
        ),
        (
            "adapters.database.backends.mssql",
            "create_mssql_connection",
            "module",
            "connect",
            ("dsn",),
            {},
        ),
        (
            "adapters.database.backends.duckdb",
            "create_duckdb_connection",
            "module",
            "connect",
            (),
            {},
        ),
        (
            "adapters.database.dolphindb.sessions.factory",
            "create_dolphindb_session",
            "module",
            "Session",
            ("localhost:8848",),
            {},
        ),
        (
            "adapters.database.sqlalchemy.driver",
            "resolve_create_engine",
            "module",
            "create_engine",
            (),
            {},
        ),
        ("adapters.cache.redis", "create_redis_client", "module", "Redis", (), {}),
        (
            "adapters.storage.credentials",
            "create_boto3_session",
            "boto3_module",
            "Session",
            (),
            {"environ": {}},
        ),
        ("adapters.storage.oss", "create_oss_auth", "oss2_module", "Auth", (), {}),
        ("adapters.storage.oss", "create_oss_bucket", "oss2_module", "Bucket", ("bucket",), {}),
        (
            "adapters.messaging.kafka",
            "create_kafka_consumer",
            "module",
            "KafkaConsumer",
            (("topic",),),
            {},
        ),
        ("adapters.messaging.kafka", "create_kafka_producer", "module", "KafkaProducer", (), {}),
        ("data.runtime.clients", "create_dask_client", "dask_module", "Client", (), {}),
        ("data.runtime.clients", "init_ray", "ray_module", "init", (), {}),
        ("data.runtime.clients", "shutdown_ray", "ray_module", "shutdown", (), {}),
    ],
)
def test_optional_consumers_preserve_explicit_sdk_without_truthiness(
    module_name: str,
    entrypoint: str,
    injection: str,
    factory: str,
    args: tuple[object, ...],
    options: dict[str, object],
    reject_truthiness: bool,
) -> None:
    """Every SDK consumer preserves the shared explicit-module contract."""

    class ExplicitModule(TestNamespace):
        def __bool__(self) -> bool:
            if reject_truthiness:
                raise AssertionError("Explicit SDK truthiness is not an admission condition")
            return False

    outcome = object()
    calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    def invoke(*args: object, **kwargs: object) -> object:
        calls.append((args, kwargs))
        return outcome

    sdk = ExplicitModule()
    owner = sdk
    *parents, leaf = factory.split(".")
    for parent in parents:
        child = TestNamespace()
        setattr(owner, parent, child)
        owner = child
    setattr(owner, leaf, invoke)
    assert (
        optional_module.require_optional(object(), feature="fixture", label="fixture", module=sdk)
        is sdk
    )
    module = importlib.import_module(f"di_effect_{module_name}")
    kwargs = {**options, injection: sdk}
    if module_name == "adapters.storage.oss":
        kwargs["credentials"] = module.OssCredentials(
            "fixture-key", "fixture-secret", "https://example.invalid"
        )
        if entrypoint == "create_oss_bucket":
            sdk.Auth = lambda *_args: outcome
    result = getattr(module, entrypoint)(*args, **kwargs)
    if entrypoint == "resolve_create_engine":
        assert result is invoke
        assert not calls
    else:
        assert result is (None if entrypoint == "shutdown_ray" else outcome)
        assert len(calls) == 1


@pytest.mark.parametrize(
    ("module_name", "entrypoint", "injection", "factory", "args", "options", "expected"),
    [
        (
            "adapters.storage.credentials",
            "create_boto3_client",
            "session",
            "client",
            ("fixture",),
            {},
            "response",
        ),
        (
            "adapters.storage.credentials",
            "create_boto3_resource",
            "session",
            "resource",
            ("fixture",),
            {},
            "response",
        ),
        (
            "adapters.storage.oss",
            "read_oss_object",
            "bucket",
            "get_object",
            ("oss://fixture/item",),
            {},
            b"response",
        ),
        (
            "adapters.storage.oss",
            "write_oss_object",
            "bucket",
            "put_object",
            ("oss://fixture/item", b"response"),
            {},
            8,
        ),
    ],
)
def test_optional_consumers_preserve_explicit_live_objects(
    module_name: str,
    entrypoint: str,
    injection: str,
    factory: str,
    args: tuple[object, ...],
    options: dict[str, object],
    expected: object,
) -> None:
    """Explicit clients and sessions never trigger implicit construction."""

    class LiveObject(TestNamespace):
        def __bool__(self) -> NoReturn:
            raise AssertionError("Explicit live-object truthiness is not admission")

    supplied = LiveObject()
    owner = supplied
    *parents, leaf = factory.split(".")
    for parent in parents:
        child = TestNamespace()
        setattr(owner, parent, child)
        owner = child
    value = b"response" if injection == "bucket" else expected
    setattr(owner, leaf, lambda *_args, **_kwargs: value)
    module = importlib.import_module(f"di_effect_{module_name}")
    result = getattr(module, entrypoint)(*args, **options, **{injection: supplied})
    assert result == expected


def test_require_optional_passthrough_dependency_error() -> None:
    class FakeOptional:
        def require(self, _feature: object = "") -> NoReturn:
            raise DependencyError("missing")

    with pytest.raises(DependencyError):
        optional_module.require_optional(FakeOptional(), feature="demo", label="fake")


def test_require_optional_wraps_unknown_error() -> None:
    class FakeOptional:
        def require(self, _feature: object = "") -> NoReturn:
            raise RuntimeError("boom")

    with pytest.raises(DependencyError) as excinfo:
        optional_module.require_optional(FakeOptional(), feature="demo", label="fake")
    assert "Failed to import fake" in excinfo.value.message


def test_require_callable_returns_callable() -> None:
    func = optional_module.require_callable(lambda value: value, message="missing callable")
    assert func("ok") == "ok"


def test_require_callable_raises_attribute_error() -> None:
    with pytest.raises(AttributeError) as excinfo:
        optional_module.require_callable(None, message="missing callable")
    assert "missing callable" in str(excinfo.value)


def test_missing_object_behavior() -> None:
    err = DependencyError("nope")
    missing = optional_module._Missing(err)
    assert bool(missing) is False
    assert "Missing" in repr(missing)
    with pytest.raises(DependencyError):
        _ = missing.foo
    with pytest.raises(DependencyError):
        missing()


def test_optional_factory_resolved_and_error_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_make_proxy(factory: object, state: object) -> object:
        captured["factory"] = factory
        captured["state"] = state
        return factory

    monkeypatch.setattr(optional_module, "_make_proxy", fake_make_proxy)
    monkeypatch.setattr(
        optional_module.importlib,
        "import_module",
        lambda _name: (_ for _ in ()).throw(RuntimeError("boom")),
    )

    factory = optional_module.optional("broken_pkg", import_path="broken_pkg")
    result = factory()
    state = captured["state"]
    assert state.status == "error"
    assert state.resolved is True
    assert state.import_done.is_set()
    assert isinstance(result, optional_module._Missing)
    assert isinstance(factory(), optional_module._Missing)


def test_optional_factory_resolved_inside_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_make_proxy(factory: object, state: object) -> object:
        captured["factory"] = factory
        captured["state"] = state
        return factory

    monkeypatch.setattr(optional_module, "_make_proxy", fake_make_proxy)
    monkeypatch.setattr(optional_module.importlib, "import_module", lambda _name: object())

    factory = optional_module.optional("json")
    state = captured["state"]

    class FakeLock:
        def __enter__(self) -> object:
            state.resolved = True
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    state.lock = FakeLock()
    state.available = True
    state.module = object()
    assert factory() is state.module


def test_optional_factory_waits_for_import(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_make_proxy(factory: object, state: object) -> object:
        captured["factory"] = factory
        captured["state"] = state
        return factory

    monkeypatch.setattr(optional_module, "_make_proxy", fake_make_proxy)
    monkeypatch.setattr(optional_module.importlib, "import_module", lambda _name: object())

    factory = optional_module.optional("json")
    state = captured["state"]
    event = threading.Event()
    event.set()

    class FakeLock:
        def __enter__(self) -> object:
            state.importing = True
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    state.lock = FakeLock()
    state.import_done = event
    state.available = True
    state.module = object()
    assert factory() is state.module


@pytest.mark.parametrize("error", [ValueError("boom"), OSError("boom")])
def test_optional_on_resolve_failure_is_contained_and_logged(
    error: Exception, caplog: pytest.LogCaptureFixture
) -> None:
    calls = []

    def on_resolve(event: object) -> NoReturn:
        calls.append(event.status)
        raise error

    opt = optional_module.optional("json", on_resolve=on_resolve)
    with caplog.at_level(logging.WARNING):
        assert opt.available is True
    assert opt.dumps([1]) == "[1]"
    assert calls == ["available"]
    [record] = caplog.records
    assert record.exc_info is not None
    assert record.exc_info[1] is error


def test_optional_repr_lazy_and_available() -> None:
    opt = optional_module.optional("json")
    assert "[lazy]" in repr(opt)
    _ = opt.available
    assert "[available]" in repr(opt)


def test_optional_repr_missing_and_version_spec(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(optional_module, "_get_version", lambda _name: Version("1.0.0"))
    opt = optional_module.optional("json", ">=99.0", import_path="json")
    _ = opt.available
    text = repr(opt)
    assert "[version_mismatch]" in text
    assert ">=99.0" in text
    assert "v1.0.0" in text

    missing = optional_module.optional("missing_pkg_repr")
    _ = missing.available
    assert "[missing]" in repr(missing)


def test_optional_unexpected_import_error_marks_broken_and_releases_waiters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken_import(_name: str) -> object:
        raise KeyError("unexpected")

    monkeypatch.setattr(optional_module.importlib, "import_module", broken_import)
    opt = optional_module.optional("broken_pkg", import_path="broken_pkg")

    results: list[bool] = []

    def access() -> None:
        results.append(opt.available)
        try:
            opt()
        except DependencyError:
            results.append(False)
        else:
            results.append(True)
        try:
            opt.require()
        except DependencyError:
            results.append(False)
        else:
            results.append(True)

    worker = threading.Thread(target=access, daemon=True)
    worker.start()
    worker.join(timeout=2.0)
    assert not worker.is_alive()
    assert results == [False, False, False]

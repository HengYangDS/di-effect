"""Tests for error hierarchy."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

from di_effect_core.diagnostics.core import DiagnosticsReport
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.injection import InjectionError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.runtime.capacity import CacheSizeExceededError
from di_effect_core.exceptions.runtime.capacity import GraphSizeExceededError
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey

# ============================================================================
# Tests
# ============================================================================


def test_error_context_roundtrip() -> None:
    err = Error("boom", code="E1", answer=42)
    updated = err.with_context(extra="value")
    assert err.context["answer"] == 42
    assert updated.context["extra"] == "value"


def test_error_log_dict_and_fingerprint() -> None:
    err = Error("boom", answer=42)
    with_code = err.with_code("E2")
    log_dict = with_code.to_log_dict()
    assert log_dict["type"] == "Error"
    assert log_dict["message"] == "boom"
    assert log_dict["code"] == "E2"
    assert log_dict["context"]["answer"] == 42
    assert with_code.fingerprint == "Error:E2"
    assert err.fingerprint == "Error"


def test_dependency_not_found_suggestions_message() -> None:
    target = NameKey("service.alphb")
    registry_keys = [NameKey("service.alpha")]
    err = DependencyNotFoundError(
        target,
        [target],
        registry_keys,
        registry_version=1,
        scope=None,
    )
    assert "Did you mean?" in str(err)
    assert err.context["suggestions"]


def test_dependency_not_found_handles_keys() -> None:
    class Foo:
        pass

    class Bar:
        pass

    registry_keys = [
        TypeKey(Foo),
        NameKey("config"),
    ]
    err = DependencyNotFoundError(
        TypeKey(Bar),
        [TypeKey(Foo), NameKey("config")],
        registry_keys,
        registry_version=3,
        scope="request",
    )
    assert "Bar" in str(err)
    assert err.context["key_type"] == "type"
    assert err.context["registry_version"] == 3
    assert err.context["scope"] == "request"
    assert err.context["path"][0].startswith("type:")
    assert err.code == "DI-REG-001"


def test_circular_dependency_error_message() -> None:
    class Foo:
        pass

    cycle = [TypeKey(Foo), NameKey("config"), TypeKey(Foo)]
    err = DependencyCycleError(cycle)
    assert "Dependency cycle" in str(err)
    assert err.code == "DI-GRAPH-001"


def test_error_is_exception() -> NoReturn:
    with pytest.raises(Error):
        raise Error("boom")


def test_error_context_limits() -> None:
    err = Error("boom", **{f"k{i}": i for i in range(10)})
    assert len(err.context) == 8


def test_error_context_limit_drops_oldest_keys() -> None:
    payload = {f"k{i}": i for i in range(12)}
    err = Error("boom", **payload)
    for i in range(4):
        assert f"k{i}" not in err.context
    for i in range(4, 12):
        assert f"k{i}" in err.context


def test_error_default_code_applies() -> None:
    class DefaultCodeError(Error):
        default_code = "DI-DEFAULT-001"

    err = DefaultCodeError("boom")
    assert err.code == "DI-DEFAULT-001"
    assert err.fingerprint == "DefaultCodeError:DI-DEFAULT-001"


def test_error_diagnostics_payload_roundtrip() -> None:
    payload = {"code": "C1", "message": "msg", "extra": 1}
    err = Error("boom", diagnostics=payload)
    assert isinstance(err.diagnostics, DiagnosticsReport)
    log_dict = err.to_log_dict()
    assert log_dict["context"]["diagnostics"]["extra"] == 1


def test_config_and_injection_errors() -> None:
    config_err = ConfigError("bad config")
    assert isinstance(config_err, Error)
    assert config_err.code == "DI-CONFIG-001"

    injection_err = InjectionError("boom")
    assert injection_err.code == "DI-INJECT-001"


@pytest.mark.parametrize(
    "error",
    [
        DependencyNotFoundError(NameKey("a"), path=[], registry_keys=[], registry_version=1),
        DependencyCycleError([NameKey("a"), NameKey("b")], registry_version=1),
        ResolutionDepthExceededError(3, 2, resolution_path=["a"]),
        GraphSizeExceededError(graph_size=3, limit=2),
        CacheSizeExceededError(cache_size=3, limit=2),
    ],
    ids=lambda error: type(error).__name__,
)
def test_with_context_and_with_code_copy_every_framework_error(error: Error) -> None:
    merged = error.with_context(extra="value")
    recoded = error.with_code("DI-TEST-001")
    for copy in (merged, recoded):
        assert type(copy) is type(error)
        assert copy.message == error.message
        assert copy is not error
        assert vars(copy) == vars(error)
    assert merged.context["extra"] == "value"
    assert merged.code == error.code
    assert recoded.code == "DI-TEST-001"
    assert recoded.context.to_dict() == error.context.to_dict()

"""Tests that the container reads dependency annotations as Python's type-hint evaluation does."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
import typing
from annotationlib import ForwardRef
from pathlib import Path
from types import ModuleType

import pytest

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Test Data
# ============================================================================

# Modules written out and imported by the tests, so that the quoted and postponed forms they
# exercise stay as written rather than as Ruff would rewrite them.
QUOTED_MODULE = """
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy


class Dependency:
    pass


class QuotedDependent:
    def __init__(self, dependency: "Inject[Dependency]") -> None:
        self.dependency = dependency


class CycleA:
    def __init__(self, b: Lazy[Inject["CycleB"]]) -> None:
        self.b = b


class CycleB:
    def __init__(self, a: Inject[CycleA]) -> None:
        self.a = a
"""
POSTPONED_MODULE = """
from __future__ import annotations

from di_effect_core.markers.injection import Inject


class Dependency:
    pass


class PostponedDependent:
    def __init__(self, dependency: Inject[Dependency]) -> None:
        self.dependency = dependency
"""

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    pass


def _load_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, source: str
) -> ModuleType:
    """Write *source* to a file and import it as module *name* for the duration of one test."""
    path = tmp_path / f"{name}.py"
    path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


# ============================================================================
# Tests
# ============================================================================


def test_type_hints_of_an_unannotated_callable_are_empty() -> None:
    assert get_type_hints_cached(lambda: None) == {}


def test_type_hints_resolve_a_local_forward_ref() -> None:
    class LocalService:
        def handler(self: LocalService, value: int) -> str:
            return str(value)

    hints = get_type_hints_cached(LocalService.handler)

    assert hints == {"self": LocalService, "value": int, "return": str}


def test_type_hints_keep_an_unresolvable_name_as_a_forward_ref() -> None:
    if typing.TYPE_CHECKING:
        from decimal import Decimal

    def handler(value: Decimal, count: int) -> int:
        return count

    hints = get_type_hints_cached(handler)

    assert isinstance(hints["value"], ForwardRef)
    assert hints["value"].__forward_arg__ == "Decimal"
    assert hints["count"] is int
    assert hints["return"] is int


def test_a_quoted_dependency_hint_is_injected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _load_module(tmp_path, monkeypatch, "di_effect_quoted_hints", QUOTED_MODULE)
    injector = Injector()
    injector.register(module.Dependency)
    injector.register(module.QuotedDependent)

    instance = injector.resolve(module.QuotedDependent)

    assert isinstance(instance.dependency, module.Dependency)


def test_a_postponed_dependency_hint_is_injected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _load_module(tmp_path, monkeypatch, "di_effect_postponed_hints", POSTPONED_MODULE)
    injector = Injector()
    injector.register(module.Dependency)
    injector.register(module.PostponedDependent)

    instance = injector.resolve(module.PostponedDependent)

    assert isinstance(instance.dependency, module.Dependency)


def test_a_lazy_string_forward_ref_breaks_a_cycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _load_module(tmp_path, monkeypatch, "di_effect_cycle_hints", QUOTED_MODULE)
    injector = Injector()
    injector.register(module.CycleA)
    injector.register(module.CycleB)

    a = injector.resolve(module.CycleA)

    b = a.b.get()
    assert isinstance(b, module.CycleB)
    assert b.a is a


def test_a_name_imported_only_for_type_checking_does_not_stop_resolution() -> None:
    if typing.TYPE_CHECKING:
        from decimal import Decimal

    class TypeCheckingOnly:
        def __init__(self, service: Inject[Service], amount: Decimal | None = None) -> None:
            self.service = service
            self.amount = amount

    injector = Injector()
    injector.register(Service)
    injector.register(TypeCheckingOnly)

    instance = injector.resolve(TypeCheckingOnly)

    assert isinstance(instance.service, Service)
    assert instance.amount is None

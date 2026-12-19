"""Tests for the di helpers: thin decorators that build computations, with no bound facade."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_core.runtime.di as runtime_di
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_di_public_surface_is_closed() -> None:
    runtime_names = sorted(vars(runtime_di))

    assert sorted(name for name in dir(di) if not name.startswith("_")) == ["injectable", "pure"]
    assert runtime_names == [
        "Computation",
        "TYPE_CHECKING",
        "_DI",
        "__builtins__",
        "__cached__",
        "__doc__",
        "__file__",
        "__loader__",
        "__name__",
        "__package__",
        "__spec__",
        "annotations",
        "di",
    ]


def test_di_injectable_runs_on_an_injector() -> None:
    injector = Injector()
    injector.register(Service)

    def compute(service: Inject[Service]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(service, Service) else 0)

    assert injector.run(di.injectable(compute)).unwrap() == 1


def test_di_pure_runs_on_an_injector() -> None:
    assert Injector().run(di.pure(lambda: 3)).unwrap() == 3

"""Integration test for DI flow."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.computation.core import Computation
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


class Repo:
    def get(self) -> str:
        return "ok"


# ============================================================================
# Tests
# ============================================================================


def test_di_run_with_computation() -> None:
    injector = Injector()
    injector.register(Repo, Repo)

    def handler(repo: Inject[Repo]) -> Result[Exception, str]:
        return Result.success(repo.get())

    comp = Computation.from_function(handler)
    result = injector.run(comp)
    assert result.unwrap() == "ok"

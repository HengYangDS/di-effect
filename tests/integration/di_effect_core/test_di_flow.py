"""Integration test for DI flow."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Helpers
# ============================================================================


class Repo:
    def get(self):
        return 'ok'


# ============================================================================
# Tests
# ============================================================================


def test_di_run_with_computation():
    injector = Injector()
    injector.register(Repo, lambda: Repo())

    def handler(repo: Inject[Repo]) -> Result[Exception, str]:
        return Result.success(repo.get())

    comp = Computation.from_function(handler)
    result = injector.run(comp)
    assert result.unwrap() == 'ok'

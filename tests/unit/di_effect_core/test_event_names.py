"""Tests that the core emits only the event names that `events.names` declares."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.computation.core import Computation
from di_effect_core.events import names
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Recorder:
    def __init__(self) -> None:
        self.names: list[str] = []

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        self.names.append(event.name)


# ============================================================================
# Tests
# ============================================================================


def test_every_emitted_event_name_is_declared_once() -> None:
    recorder = Recorder()
    hooks = HookManager()
    hooks.register(recorder)
    injector = Injector(config=DIConfig(auto_compile=True, compile_threshold=1), hooks=hooks)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    computation = Computation.from_function(compute)
    injector.run(computation)
    injector.run(computation)
    with injector.scope():
        pass

    declared = {
        value for name, value in vars(names).items() if name.isupper() and isinstance(value, str)
    }
    assert len(declared) == 10
    assert set(recorder.names) <= declared
    assert {names.PLAN_COMPILE, names.PLAN_RUN, names.SCOPE_ENTER, names.SCOPE_EXIT} <= set(
        recorder.names
    )

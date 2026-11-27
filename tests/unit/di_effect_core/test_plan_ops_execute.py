"""Tests for plan execution error paths."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.plan_ops.execute import execute_plan
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result

# ============================================================================
# Tests
# ============================================================================


def test_execute_plan_emits_error_event() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: object) -> None:
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)

    def compute() -> Result[Exception, object]:
        raise RuntimeError("boom")

    comp = Computation.from_function(compute)
    plan = injector.compile_spec(comp)

    with pytest.raises(RuntimeError):
        execute_plan(injector, plan, {})

    assert "di.plan.run" in events

"""Tests for di_effect_orchestration.patterns.saga."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_orchestration.patterns.saga import SagaOutcome
from di_effect_orchestration.patterns.saga import SagaStep
from di_effect_orchestration.patterns.saga import run_saga

# ============================================================================
# Tests
# ============================================================================


def test_run_saga_success() -> None:
    steps = [
        SagaStep("a", lambda state: (state or 0) + 1),
        SagaStep("b", lambda state: state * 2),
    ]

    outcome = run_saga(steps, initial=1)
    assert isinstance(outcome, SagaOutcome)
    assert outcome.completed == ("a", "b")
    assert outcome.compensated == ()
    assert outcome.result == 4
    assert outcome.error is None


def test_run_saga_failure_compensates() -> None:
    calls = []

    def action_one(state: object) -> object:
        return (state or 0) + 1

    def compensate_one(state: object) -> None:
        calls.append(("compensate_one", state))

    def action_two(_state: object) -> NoReturn:
        raise RuntimeError("boom")

    steps = [
        SagaStep("one", action_one, compensate=compensate_one),
        SagaStep("two", action_two),
    ]

    outcome = run_saga(steps, initial=0)
    assert outcome.completed == ("one",)
    assert outcome.compensated == ("one",)
    assert isinstance(outcome.error, RuntimeError)
    assert calls == [("compensate_one", 1)]


def test_run_saga_compensation_errors_are_captured() -> None:
    calls = []

    def action_one(state: object) -> object:
        return (state or 0) + 1

    def compensate_one(_state: object) -> NoReturn:
        calls.append("compensate_one")
        raise RuntimeError("compensate failed")

    def action_two(_state: object) -> NoReturn:
        raise RuntimeError("boom")

    steps = [
        SagaStep("one", action_one, compensate=compensate_one),
        SagaStep("two", action_two, compensate=lambda _: None),
    ]

    outcome = run_saga(steps, initial=0)
    assert outcome.completed == ("one",)
    assert outcome.compensated == ("one",)
    assert isinstance(outcome.error, RuntimeError)
    assert calls == ["compensate_one"]


def test_run_saga_skips_missing_compensate() -> None:
    steps = [
        SagaStep("one", lambda state: (state or 0) + 1),
        SagaStep("two", lambda _state: _state / 0),
    ]

    outcome = run_saga(steps, initial=0)
    assert outcome.completed == ("one",)
    assert outcome.compensated == ()
    assert isinstance(outcome.error, Exception)


def test_saga_step_validation() -> None:
    with pytest.raises(TypeError):
        SagaStep("step", action="nope")
    with pytest.raises(TypeError):
        SagaStep("step", action=lambda _: None, compensate="bad")


class _Plain(Exception):
    """An exception that no built-in family holds."""


@pytest.mark.parametrize(
    "error",
    [_Plain("p"), ContractError("c"), KeyboardInterrupt()],
    ids=["plain", "framework", "base"],
)
def test_run_saga_compensates_for_every_exception(error: BaseException) -> None:
    compensated: list[str] = []

    def fail(_state: object) -> NoReturn:
        raise error

    steps = [
        SagaStep("one", lambda state: state, compensate=lambda _: compensated.append("one")),
        SagaStep("two", fail),
    ]
    if not isinstance(error, _Plain):
        with pytest.raises(type(error)):
            run_saga(steps, initial=1)
    else:
        assert run_saga(steps, initial=1).error is error
    assert compensated == ["one"]

"""Tests for di_effect_orchestration.saga.saga."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_orchestration.saga.saga import SagaOutcome
from di_effect_orchestration.saga.saga import SagaStep
from di_effect_orchestration.saga.saga import run_saga

# ============================================================================
# Tests
# ============================================================================


def test_run_saga_success():
    steps = [
        SagaStep('a', lambda state: (state or 0) + 1),
        SagaStep('b', lambda state: state * 2),
    ]

    outcome = run_saga(steps, initial=1)
    assert isinstance(outcome, SagaOutcome)
    assert outcome.completed == ('a', 'b')
    assert outcome.compensated == ()
    assert outcome.result == 4
    assert outcome.error is None


def test_run_saga_failure_compensates():
    calls = []

    def action_one(state):
        return (state or 0) + 1

    def compensate_one(state):
        calls.append(('compensate_one', state))

    def action_two(_state):
        raise RuntimeError('boom')

    steps = [
        SagaStep('one', action_one, compensate=compensate_one),
        SagaStep('two', action_two),
    ]

    outcome = run_saga(steps, initial=0)
    assert outcome.completed == ('one',)
    assert outcome.compensated == ('one',)
    assert isinstance(outcome.error, RuntimeError)
    assert calls == [('compensate_one', 1)]


def test_run_saga_compensation_errors_are_captured():
    calls = []

    def action_one(state):
        return (state or 0) + 1

    def compensate_one(_state):
        calls.append('compensate_one')
        raise RuntimeError('compensate failed')

    def action_two(_state):
        raise RuntimeError('boom')

    steps = [
        SagaStep('one', action_one, compensate=compensate_one),
        SagaStep('two', action_two, compensate=lambda _: None),
    ]

    outcome = run_saga(steps, initial=0)
    assert outcome.completed == ('one',)
    assert outcome.compensated == ('one',)
    assert isinstance(outcome.error, RuntimeError)
    assert calls == ['compensate_one']


def test_run_saga_skips_missing_compensate():
    steps = [
        SagaStep('one', lambda state: (state or 0) + 1),
        SagaStep('two', lambda _state: _state / 0),
    ]

    outcome = run_saga(steps, initial=0)
    assert outcome.completed == ('one',)
    assert outcome.compensated == ()
    assert isinstance(outcome.error, Exception)


def test_saga_step_validation():
    with pytest.raises(TypeError):
        SagaStep('step', action='nope')
    with pytest.raises(TypeError):
        SagaStep('step', action=lambda _: None, compensate='bad')

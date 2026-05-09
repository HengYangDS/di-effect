"""Tests for core IO/State/Writer computations."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.computation.io import IO
from di_effect_core.computation.state import State
from di_effect_core.computation.writer import Writer
from di_effect_core.computation.writer import _merge_logs
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Tests
# ============================================================================


def test_io_from_callable_success_and_failure() -> None:
    ok = IO.from_callable(lambda: 10)
    assert ok.run() == Success(10)

    def boom() -> None:
        raise ValueError('bad')

    bad = IO.from_callable(boom)
    result = bad.run()
    assert isinstance(result, Failure)


def test_io_map_flat_map_and_effect() -> None:
    io = IO.from_callable(lambda: 2).map(lambda value: value + 1)
    assert io.run() == Success(3)

    chained = IO.from_callable(lambda: 2).flat_map(
        lambda value: IO.from_callable(lambda: value * 3)
    )
    assert chained.run() == Success(6)

    effect = io.to_effect()
    assert effect.run(None).value == 3


def test_state_map_flat_map_and_effect() -> None:
    state = State.from_callable(lambda s: (s + 1, s + 1))
    mapped = state.map(lambda value: value * 2)
    result = mapped.run(1)
    assert result.value == (4, 2)

    chained = state.flat_map(lambda value: State.from_callable(lambda s: (value + s, s)))
    assert chained.run(1).value == (4, 2)

    effect = state.to_effect()
    assert effect.run(1).value == (2, 2)


def test_writer_merge_logs_and_map_flat_map() -> None:
    assert _merge_logs(None, 'a') == 'a'
    assert _merge_logs('a', None) == 'a'
    assert _merge_logs('a', 'b') == 'ab'
    assert _merge_logs({'a': 1}, {'b': 2}) == {'a': 1, 'b': 2}
    assert _merge_logs({'a': 1}, {'a': 2}) == {'a': 2}

    class BadLog:
        def __add__(self, _other: object) -> object:
            raise TypeError('boom')

    merged = _merge_logs(BadLog(), BadLog())
    assert isinstance(merged, tuple)

    writer = Writer.from_callable(lambda: (1, 'a')).map(lambda value: value + 1)
    assert writer.run().value == (2, 'a')

    chained = Writer.from_callable(lambda: (1, 'a')).flat_map(
        lambda value: Writer.from_callable(lambda: (value + 1, 'b'))
    )
    assert chained.run().value == (2, 'ab')

    effect = writer.to_effect()
    assert effect.run(None).value == (2, 'a')

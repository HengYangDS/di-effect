"""Law checks for core computation algebras."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.computation.io import IO
from di_effect_core.computation.reader import Reader
from di_effect_core.computation.state import State
from di_effect_core.computation.writer import Writer
from di_effect_test.laws import assert_functor_composition
from di_effect_test.laws import assert_functor_identity
from di_effect_test.laws import assert_monad_associativity
from di_effect_test.laws import assert_monad_left_identity
from di_effect_test.laws import assert_monad_right_identity

# ============================================================================
# Private Helpers
# ============================================================================


def _run_io(io_value: IO, _ctx: object = None) -> object:
    return io_value.run()


def _run_reader(reader_value: Reader, ctx: object) -> object:
    return reader_value.run(ctx)


def _run_state(state_value: State, ctx: object) -> object:
    return state_value.run(ctx)


def _run_writer(writer_value: Writer, _ctx: object = None) -> object:
    return writer_value.run()


# ============================================================================
# Tests
# ============================================================================


def test_io_laws() -> None:
    pure = lambda value: IO.from_callable(lambda: value)
    bind = lambda inst, fn: inst.flat_map(fn)
    map_fn = lambda inst, fn: inst.map(fn)

    f = lambda value: IO.from_callable(lambda: value + 1)
    g = lambda value: IO.from_callable(lambda: value * 2)
    m = IO.from_callable(lambda: 2)

    assert_functor_identity(m, map_fn, _run_io)
    assert_functor_composition(m, map_fn, _run_io, lambda v: v + 3, lambda v: v * 2)
    assert_monad_left_identity(1, pure, bind, _run_io, f)
    assert_monad_right_identity(m, pure, bind, _run_io)
    assert_monad_associativity(m, bind, _run_io, f, g)


def test_reader_laws() -> None:
    pure = lambda value: Reader.from_callable(lambda _ctx: value)
    bind = lambda inst, fn: inst.flat_map(fn)
    map_fn = lambda inst, fn: inst.map(fn)

    f = lambda value: Reader.from_callable(lambda ctx: value + ctx)
    g = lambda value: Reader.from_callable(lambda ctx: value * ctx)
    m = Reader.from_callable(lambda ctx: ctx + 1)
    ctx = 3

    assert_functor_identity(m, map_fn, _run_reader, ctx)
    assert_functor_composition(m, map_fn, _run_reader, lambda v: v + 2, lambda v: v * 3, ctx)
    assert_monad_left_identity(2, pure, bind, _run_reader, f, ctx)
    assert_monad_right_identity(m, pure, bind, _run_reader, ctx)
    assert_monad_associativity(m, bind, _run_reader, f, g, ctx)


def test_state_laws() -> None:
    pure = lambda value: State.from_callable(lambda state: (value, state))
    bind = lambda inst, fn: inst.flat_map(fn)
    map_fn = lambda inst, fn: inst.map(fn)

    f = lambda value: State.from_callable(lambda state: (value + state, state + 1))
    g = lambda value: State.from_callable(lambda state: (value * 2, state + 2))
    m = State.from_callable(lambda state: (state + 1, state + 1))
    ctx = 1

    assert_functor_identity(m, map_fn, _run_state, ctx)
    assert_functor_composition(m, map_fn, _run_state, lambda v: v + 2, lambda v: v * 3, ctx)
    assert_monad_left_identity(2, pure, bind, _run_state, f, ctx)
    assert_monad_right_identity(m, pure, bind, _run_state, ctx)
    assert_monad_associativity(m, bind, _run_state, f, g, ctx)


def test_writer_laws() -> None:
    pure = lambda value: Writer.from_callable(lambda: (value, []))
    bind = lambda inst, fn: inst.flat_map(fn)
    map_fn = lambda inst, fn: inst.map(fn)

    f = lambda value: Writer.from_callable(lambda: (value + 1, ['f']))
    g = lambda value: Writer.from_callable(lambda: (value * 2, ['g']))
    m = Writer.from_callable(lambda: (2, ['init']))

    assert_functor_identity(m, map_fn, _run_writer)
    assert_functor_composition(m, map_fn, _run_writer, lambda v: v + 2, lambda v: v * 3)
    assert_monad_left_identity(2, pure, bind, _run_writer, f)
    assert_monad_right_identity(m, pure, bind, _run_writer)
    assert_monad_associativity(m, bind, _run_writer, f, g)

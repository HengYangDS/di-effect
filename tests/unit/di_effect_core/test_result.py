"""Tests for Result."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import NoReturn

import pytest

import di_effect_core.result.base as base_module
from di_effect_core.result.base import Result
from di_effect_core.result.base import UnwrapError
from di_effect_core.result.base import _next_error
from di_effect_core.result.logging import to_log_dict
from di_effect_core.result.safe import attempt
from di_effect_core.result.safe import flat_map_safe
from di_effect_core.result.safe import map_safe
from di_effect_core.result.safe import safe
from di_effect_core.serde.core import safe_encode as log_safe_encode
from di_effect_core.serde.exceptions import serialize_exception as log_serialize_exception

# ============================================================================
# Tests
# ============================================================================


def test_result_map_and_flat_map() -> None:
    result = Result.success(2).map(lambda v: v + 1).flat_map(lambda v: Result.success(v * 3))
    assert result.unwrap() == 9


def test_result_map_error_and_fold() -> None:
    failure = Result.failure(ValueError('boom')).map_error(lambda e: RuntimeError(str(e)))
    assert failure.is_failure()
    message = failure.fold(str, lambda _: 'ok')
    assert message == 'boom'


def test_result_sealed_and_abstract() -> None:
    with pytest.raises(TypeError):

        class Bad(Result):
            pass

    with pytest.raises(TypeError):
        Result()


def test_result_allows_generic_alias_subclass() -> None:
    original_sealed = Result._sealed
    try:
        Result._sealed = False

        class GenericAlias(Result):
            pass
    finally:
        Result._sealed = original_sealed

    GenericAlias.__origin__ = Result
    GenericAlias.__init_subclass__()

    assert GenericAlias.__origin__ is Result


def test_result_success_paths_and_error_chain() -> None:
    success = Result.success(2)
    assert success.unwrap() == 2
    assert success.expect('ok') == 2
    assert success.fold(lambda e: 'bad', lambda v: v + 1) == 3
    assert success.error_chain == []


def test_result_equality_with_metadata() -> None:
    assert Result.success(1) == Result.success(1)
    assert Result.success(1, tracing={'a': 1}) != Result.success(1, tracing={'a': 2})


def test_unwrap_failure_raises() -> None:
    failure = Result.failure(ValueError('boom'))
    with pytest.raises(UnwrapError):
        failure.unwrap()


def test_result_flat_map_merges_metadata() -> None:
    left = Result.success(1, tracing={'a': 1}, audit={'x': 1})
    right = Result.success(2, tracing={'a': 2, 'b': 3}, audit={'y': 2})
    merged = left.flat_map(lambda _: right)
    assert merged.tracing_context['a'] == 2
    assert merged.tracing_context['b'] == 3
    assert merged.audit_metadata['x'] == 1
    assert merged.audit_metadata['y'] == 2


def test_result_flat_map_failure_passthrough() -> None:
    failure = Result.failure(ValueError('boom'))
    seen = []
    result = failure.flat_map(lambda _v: seen.append(True) or Result.success(1))
    assert result.is_failure()
    assert seen == []


def test_result_sequence_merges_metadata() -> None:
    first = Result.success(1, tracing={'a': 1})
    second = Result.failure(ValueError('boom'), tracing={'a': 2, 'b': 3})
    third = Result.success(3, tracing={'c': 4})
    result = Result.sequence([first, second, third])
    assert result.is_failure()
    assert result.tracing_context['a'] == 2
    assert result.tracing_context['b'] == 3
    assert 'c' not in result.tracing_context


def test_safe_helpers_capture_and_merge_metadata() -> None:
    ok_result = Result.success(1, tracing={'a': 1})

    def _boom(_value: int) -> int:
        raise ValueError('boom')

    mapped = map_safe(ok_result, _boom, exceptions=(ValueError,))
    assert mapped.is_failure()
    assert mapped.tracing_context['a'] == 1

    next_result = Result.success(5, tracing={'b': 2})
    chained = flat_map_safe(ok_result, lambda _v: next_result)
    assert chained.is_success()
    assert chained.tracing_context['a'] == 1
    assert chained.tracing_context['b'] == 2


def test_next_error_uses_context_when_cause_missing() -> None:
    try:
        raise ValueError('inner')
    except ValueError:
        try:
            raise RuntimeError('outer')
        except RuntimeError as exc:
            next_error = _next_error(exc)
            assert isinstance(next_error, ValueError)

    attempted = attempt(lambda v: v + 1, 2)
    assert attempted.unwrap() == 3

    @safe((ValueError,))
    def maybe(value: int) -> int:
        if value < 0:
            raise ValueError('bad')
        return value * 2

    assert maybe(2).unwrap() == 4
    assert maybe(-1).is_failure()


def test_safe_helpers_error_paths() -> None:
    def boom() -> int:
        raise ValueError('boom')

    failed = attempt(boom)
    assert failed.is_failure()

    @safe((ValueError,))
    def fail_value() -> int:
        raise ValueError('bad')

    assert fail_value().is_failure()

    @safe((ValueError,))
    def fail_other() -> int:
        raise RuntimeError('other')

    with pytest.raises(RuntimeError):
        fail_other()

    failure = Result.failure(ValueError('boom'))
    mapped = map_safe(failure, lambda v: v + 1)
    assert mapped is failure

    flat_mapped = flat_map_safe(failure, lambda v: Result.success(v + 1))
    assert flat_mapped is failure

    success = Result.success(1, tracing={'a': 1}, audit={'b': 2})

    def raise_in_map(_value: int) -> int:
        raise ValueError('boom')

    mapped_error = map_safe(success, raise_in_map, exceptions=(ValueError,))
    assert mapped_error.is_failure()
    assert mapped_error.tracing_context['a'] == 1
    assert mapped_error.audit_metadata['b'] == 2

    def raise_in_flat(_value: int) -> NoReturn:
        raise ValueError('boom')

    flat_error = flat_map_safe(success, raise_in_flat, exceptions=(ValueError,))
    assert flat_error.is_failure()
    assert flat_error.tracing_context['a'] == 1
    assert flat_error.audit_metadata['b'] == 2


def test_safe_helpers_default_exceptions() -> None:
    @safe()
    def fail_type() -> int:
        raise TypeError('boom')

    assert fail_type().is_failure()

    success = Result.success(1, tracing={'a': 1})

    def explode(_value: int) -> int:
        raise ValueError('boom')

    mapped = map_safe(success, explode)
    assert mapped.is_failure()
    assert mapped.tracing_context['a'] == 1

    def explode_flat(_value: int) -> NoReturn:
        raise ValueError('boom')

    flat_mapped = flat_map_safe(success, explode_flat)
    assert flat_mapped.is_failure()


def test_to_log_dict_redacts_metadata() -> None:
    result = Result.success(1, tracing={'token': 'secret', 'ok': True}, audit={'id': 3})
    payload = to_log_dict(result, redact_keys={'token'})
    assert payload['success'] is True
    assert payload['tracing']['token'] == '***'
    assert payload['tracing']['ok'] is True
    assert payload['audit']['id'] == 3


def test_outcomes_module_reload_and_variants() -> None:
    import di_effect_core.result.outcomes as outcomes

    original_sealed = Result._sealed
    Result._sealed = False
    try:
        module = importlib.reload(outcomes)
    finally:
        Result._sealed = original_sealed
    success = module.Success(42)
    failure = module.Failure(ValueError('boom'))
    assert success.value == 42
    assert isinstance(failure.error, ValueError)
    assert module.Result._sealed is True


def test_result_error_chain_with_cause_and_context() -> None:
    try:
        raise ValueError('inner')
    except ValueError as inner:
        try:
            raise RuntimeError('outer') from inner
        except RuntimeError as outer:
            failure = Result.failure(outer)
            chain = failure.error_chain
            assert chain[0] is outer
            assert inner in chain

    suppressed = RuntimeError('top')
    suppressed.__context__ = ValueError('ctx')
    suppressed.__suppress_context__ = True
    assert Result.failure(suppressed).error_chain == [suppressed]
    assert Result.failure('boom').error_chain == []


def test_result_with_tracing_and_audit_merges() -> None:
    result = Result.success(1, tracing={'a': 1}, audit={'x': 1})
    updated = result.with_tracing({'b': 2}).with_audit({'y': 2})
    assert updated.tracing_context['a'] == 1
    assert updated.tracing_context['b'] == 2
    assert updated.audit_metadata['x'] == 1
    assert updated.audit_metadata['y'] == 2


def test_result_or_else_and_map_error_on_success() -> None:
    success = Result.success(2)
    mapped = success.map_error(lambda err: RuntimeError(str(err)))
    assert mapped.is_success()
    fallback = success.or_else(lambda err: Result.success(99))
    assert fallback.unwrap() == 2


def test_result_expect_and_map_failure() -> None:
    failure = Result.failure(ValueError('boom'))
    with pytest.raises(UnwrapError) as exc:
        failure.expect('expected failure')
    assert 'expected failure' in str(exc.value)

    mapped = failure.map(lambda value: value + 1)
    assert mapped.is_failure()


def test_result_sequence_success_and_traverse() -> None:
    seq = Result.sequence([Result.success(1), Result.success(2)])
    assert seq.unwrap() == [1, 2]

    traversed = Result.traverse([1, 2], lambda v: Result.success(v * 2))
    assert traversed.unwrap() == [2, 4]


def test_to_log_dict_failure_and_invalid_result() -> None:
    failure = Result.failure(ValueError('boom'), tracing={'t': 1}, audit={'a': 2})
    payload = to_log_dict(failure)
    assert payload['success'] is False
    assert payload['error']['message'] == 'boom'

    class FakeResult:
        def __init__(self) -> None:
            self.tracing_context = {'token': 'secret'}
            self.audit_metadata = {'id': 1}

    invalid_payload = to_log_dict(FakeResult(), redact_keys={'token'})
    assert invalid_payload['success'] is False
    assert invalid_payload['error'] == 'Invalid Result'
    assert invalid_payload['tracing']['token'] == '***'


def test_result_logging_wrappers() -> None:
    exc = ValueError('boom')
    payload = log_serialize_exception(exc)
    assert payload['type'] == 'ValueError'
    assert payload['message'] == 'boom'
    assert log_safe_encode({'ok': True}) == {'ok': True}


def test_resolve_outcomes_cache_refresh() -> None:
    import di_effect_core.result.outcomes as outcomes

    original = base_module._cached_outcomes
    try:
        base_module._cached_outcomes = (object(), object())
        success, failure = base_module._resolve_outcomes()
        assert success is outcomes.Success
        assert failure is outcomes.Failure
        cached = base_module._resolve_outcomes()
        assert cached == (outcomes.Success, outcomes.Failure)
    finally:
        base_module._cached_outcomes = original


def test_resolve_outcomes_uses_importlib_when_parent_package_lacks_child_attr() -> None:
    import di_effect_core.result as result_pkg
    import di_effect_core.result.outcomes as outcomes

    original_cache = base_module._cached_outcomes
    original_attr = getattr(result_pkg, 'outcomes', None)
    had_attr = hasattr(result_pkg, 'outcomes')
    try:
        base_module._cached_outcomes = None
        if had_attr:
            delattr(result_pkg, 'outcomes')
        success, failure = base_module._resolve_outcomes()
        assert success is outcomes.Success
        assert failure is outcomes.Failure
    finally:
        base_module._cached_outcomes = original_cache
        if had_attr:
            result_pkg.outcomes = original_attr


def test_next_error_suppressed_context() -> None:
    error = RuntimeError('boom')
    error.__context__ = ValueError('ctx')
    error.__suppress_context__ = True
    assert _next_error(error) is None


def test_error_chain_handles_cycle() -> None:
    error = RuntimeError('loop')
    error.__cause__ = error
    chain = Result.failure(error).error_chain
    assert chain == [error]

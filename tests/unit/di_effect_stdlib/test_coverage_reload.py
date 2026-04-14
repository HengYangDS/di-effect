"""Coverage reload tests for stdlib modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging

# ============================================================================
# Tests
# ============================================================================


def test_stdlib_init_reload():
    import di_effect_stdlib as stdlib_pkg
    import di_effect_stdlib.casting as casting_pkg
    import di_effect_stdlib.config as config_pkg
    import di_effect_stdlib.constants as constants_pkg
    import di_effect_stdlib.logging as logging_pkg
    import di_effect_stdlib.typeguards as typeguards_pkg

    for module in (
        stdlib_pkg,
        config_pkg,
        constants_pkg,
        typeguards_pkg,
    ):
        reloaded = importlib.reload(module)
        assert reloaded.__all__ == []
    
    reloaded_casting = importlib.reload(casting_pkg)
    assert reloaded_casting.__all__ == ['cast', 'cast_result', 'try_cast']
    
    reloaded_logging = importlib.reload(logging_pkg)
    assert 'get_logger' in reloaded_logging.__all__


def test_stdlib_constants_reload():
    import di_effect_stdlib.constants.bools as bool_constants
    import di_effect_stdlib.constants.limits as limit_constants
    import di_effect_stdlib.constants.strings as string_constants
    import di_effect_stdlib.constants.types as type_constants

    bool_constants = importlib.reload(bool_constants)
    limit_constants = importlib.reload(limit_constants)
    string_constants = importlib.reload(string_constants)
    type_constants = importlib.reload(type_constants)

    assert bool_constants.STR_TO_BOOL['true'] is True
    assert bool_constants.STR_TO_BOOL['false'] is False
    assert limit_constants.DEFAULT_LRU_CACHE_SIZE > 0
    assert string_constants.DEFAULT_DELIMITER == ','
    assert string_constants.DECIMAL_POINT == '.'
    assert type_constants.DICT_TYPE_ARGS == 2


def test_stdlib_typeguards_reload():
    import di_effect_stdlib.typeguards._shared as shared_guards
    import di_effect_stdlib.typeguards.collections as collections_guards
    import di_effect_stdlib.typeguards.errors as error_guards
    import di_effect_stdlib.typeguards.lists as list_guards
    import di_effect_stdlib.typeguards.numbers as number_guards
    import di_effect_stdlib.typeguards.typing as typing_guards

    shared_guards = importlib.reload(shared_guards)
    collections_guards = importlib.reload(collections_guards)
    error_guards = importlib.reload(error_guards)
    list_guards = importlib.reload(list_guards)
    number_guards = importlib.reload(number_guards)
    typing_guards = importlib.reload(typing_guards)

    assert shared_guards._is_non_bool_instance(1, int) is True
    assert shared_guards._is_non_bool_instance(True, int) is False
    assert collections_guards.is_mapping({'alpha': 1}) is True
    assert collections_guards.is_iterable_not_string([1]) is True
    assert collections_guards.is_iterable_not_string('hi') is False
    assert isinstance(error_guards.make_cast_type_error('x', 'int'), TypeError)
    assert list_guards.filter_none_types((int, type(None))) == [int]
    assert number_guards.is_numeric(2.0) is True
    assert number_guards.is_numeric(False) is False
    assert typing_guards.is_none_value(None) is True
    assert typing_guards.has_type_args((int,)) is True


def test_stdlib_logging_shared_reload(monkeypatch):
    import di_effect_stdlib.logging._shared as logging_shared

    logging_shared = importlib.reload(logging_shared)
    assert logging_shared._level_to_int('info') == logging.INFO

    pid = logging_shared._get_current_pid()
    thread_id, thread_name = logging_shared._get_thread_info()
    assert isinstance(pid, int)
    assert isinstance(thread_id, int)
    assert isinstance(thread_name, str)

    def raise_oserror():
        raise OSError('boom')

    monkeypatch.setattr(logging_shared.platform, 'node', raise_oserror)
    logging_shared._get_node_name.cache_clear()
    assert logging_shared._get_node_name() == 'unknown'

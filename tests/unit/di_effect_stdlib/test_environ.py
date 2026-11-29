"""Tests for raw environment access."""

# ============================================================================
# Imports
# ============================================================================

import os

import pytest

import di_effect_stdlib.config.environ as env_module

# ============================================================================
# Tests
# ============================================================================


def test_expand_env_var_empty_and_plain() -> None:
    assert env_module.expand_env_var("") == ""
    assert env_module.expand_env_var("plain", max_depth=0) == "plain"
    assert env_module.expand_env_var("50%", max_depth=0) == "50%"


def test_expand_env_var_recursion_and_depth_guard() -> None:
    with env_module.with_env(INNER="value", OUTER="$INNER"):
        assert env_module.expand_env_var("$OUTER") == "value"

    with env_module.with_env(OUTER="$INNER"), pytest.raises(RuntimeError):
        env_module.expand_env_var("$OUTER", max_depth=0)


def test_resolve_env_key_and_raw_value() -> None:
    env = {"Foo": "bar"}
    assert env_module.resolve_env_key("Foo", environ=env) == "Foo"
    assert env_module.resolve_env_key("foo", environ=env) == "Foo"
    assert env_module.resolve_env_key("foo", environ=env, case_insensitive=False) is None
    assert env_module.get_env_raw("foo", environ=env) == "bar"
    assert env_module.get_env_raw("missing", environ=env) is None


def test_resolve_env_key_cache_same_size_updates() -> None:
    original_cache = dict(env_module._ENV_KEY_CACHE)
    original_size = env_module._ENV_KEY_CACHE_SIZE
    try:
        env_module._set_env_key_cache({"foo": "Foo"}, 1)
        assert env_module._resolve_env_key_cached("foo", {"BAR": "1"}) is None
        assert env_module._resolve_env_key_cached("foo", {"FOO": "1"}) == "FOO"
    finally:
        env_module._set_env_key_cache(original_cache, original_size)


def test_read_env_value_missing_and_empty() -> None:
    env = {"EMPTY": "", "VALUE": "x"}
    assert env_module.read_env_value("MISSING", environ=env) is env_module.ENV_MISSING
    assert env_module.read_env_value("EMPTY", environ=env) is env_module.ENV_EMPTY
    assert env_module.read_env_value("VALUE", environ=env) == "x"


def test_with_env_restores_environment() -> None:
    key = "DI_EFFECT_ENV_TEST"
    original = os.environ.get(key)
    with env_module.with_env(**{key: "value"}):
        assert os.environ.get(key) == "value"
    assert os.environ.get(key) == original

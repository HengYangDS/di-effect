"""Tests that the encoder never fails and writes no memory address."""

# ============================================================================
# Imports
# ============================================================================

import json
import threading
from collections.abc import Generator
from typing import NoReturn

import pytest

import di_effect_core.serde.core as serde_module
from di_effect_core.serde.core import SafeJSONEncoder
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Private Helpers
# ============================================================================


class _Sentinel:
    def __repr__(self) -> str:
        return "sentinel"


class _Plain:
    pass


def _function() -> None:
    pass


def _generator() -> Generator[int]:
    yield 1


def _bad_repr(error: Exception) -> object:
    class BadRepr:
        def __repr__(self) -> str:
            raise error

    return BadRepr()


# ============================================================================
# Tests
# ============================================================================


def test_safe_encode_never_raises_on_encoder_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_obj: object, _seen: object = None, _max_collection_size: object = None) -> NoReturn:
        raise OSError("boom")

    monkeypatch.setattr(serde_module._safe_encode_dispatcher, "dispatch", lambda _t: boom)
    assert safe_encode(_Sentinel()) == "sentinel"


@pytest.mark.parametrize(
    "error",
    [ZeroDivisionError("z"), OSError("o"), AssertionError("a"), IndexError("i"), ValueError("v")],
    ids=lambda error: type(error).__name__,
)
def test_an_object_whose_repr_raises_encodes_without_an_address(error: Exception) -> None:
    value = _bad_repr(error)
    assert safe_encode(value) == "<Unrepresentable BadRepr>"
    assert json.loads(json.dumps(value, cls=SafeJSONEncoder)) == "<Unrepresentable BadRepr>"


def test_a_plain_object_encodes_to_text_that_depends_on_its_type_only() -> None:
    expected = f"<{_Plain.__module__}.{_Plain.__qualname__} object>"
    assert safe_encode(_Plain()) == expected
    assert safe_encode(_Plain()) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (_function, f"<function {_function.__qualname__}>"),
        (lambda: None, "<function <lambda>>"),
        (threading.Lock(), "<unlocked _thread.lock object>"),
        (_generator(), f"<generator object {_generator.__qualname__}>"),
    ],
    ids=["function", "lambda", "lock", "generator"],
)
def test_a_built_in_repr_encodes_without_its_address(value: object, expected: str) -> None:
    assert safe_encode(value) == expected
    assert json.loads(json.dumps(value, cls=SafeJSONEncoder)) == expected


def test_a_cycle_marker_holds_no_address() -> None:
    cycle: list[object] = []
    cycle.append(cycle)
    encoded = safe_encode(cycle)
    assert encoded == ["<CycleDetected: list>"]


def test_an_unreadable_type_name_still_encodes() -> None:
    class BrokenMeta(type):
        def __getattribute__(cls, name: str) -> object:
            if name in {"__name__", "__qualname__", "__module__"}:
                raise RuntimeError("boom")
            return super().__getattribute__(name)

    class BadType(metaclass=BrokenMeta):
        def __repr__(self) -> str:
            raise RuntimeError("boom")

    assert safe_encode(BadType()) == "<Unrepresentable UnknownType>"

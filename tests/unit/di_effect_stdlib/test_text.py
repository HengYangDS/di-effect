"""Tests for stdlib text helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.text as text_module

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: bool, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: str = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_find_section() -> None:
    lines = ['[one]', 'a=1', '', '[two]', 'b=2']
    assert text_module.find_section(lines, 'one') == (0, 3)
    assert text_module.find_section(lines, 'two') == (3, 5)
    assert text_module.find_section(lines, 'missing') == (-1, -1)


def test_require_section_raises() -> None:
    with pytest.raises(ValueError):
        text_module.require_section(['[x]'], 'missing')


def test_require_section_success() -> None:
    lines = ['[one]', 'a=1']
    assert text_module.require_section(lines, 'one') == (0, 2)


def test_to_snake_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(False))
    assert text_module.to_snake('MyValue') == 'my_value'


def test_to_camel_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(False))
    assert text_module.to_camel('my_value', upper_first=False) == 'myValue'


def test_humanize_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(text_module, '_HUMANIZE', FakeOptional(False))
    assert text_module.humanize_number(1000) == '1000'


def test_inflection_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyInflection:
        def underscore(self, value: str) -> str:
            return 'underscore:' + value

        def camelize(self, value: str, uppercase_first_letter: bool = True) -> str:
            prefix = 'Camel' if uppercase_first_letter else 'camel'
            return prefix + ':' + value

    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(True, DummyInflection()))
    assert text_module.to_snake('X') == 'underscore:X'
    assert text_module.to_camel('y', upper_first=True) == 'Camel:y'


def test_humanize_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyHumanize:
        def intword(self, value: object) -> str:
            return 'human:' + str(value)

    monkeypatch.setattr(text_module, '_HUMANIZE', FakeOptional(True, DummyHumanize()))
    assert text_module.humanize_number(42) == 'human:42'


def test_to_camel_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(False))
    assert text_module.to_camel('', upper_first=True) == ''
